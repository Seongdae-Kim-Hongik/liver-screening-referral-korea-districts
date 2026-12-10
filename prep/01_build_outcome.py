import csv, json, os, sys, collections, hashlib

H = os.environ['PROJECT_ROOT']
RAW = H + '/raw'
MAP = H + '/boundary/검진_코드대응_검토용.csv'
CODES = H + '/boundary/DB_229코드.csv'
OUT = H + '/산출'
YEARS = range(2018, 2025)
ITEMS = ('B01', 'B02', 'B03', 'B04', 'B05', 'B06')

m = {}
for r in csv.DictReader(open(MAP, encoding='utf-8-sig')):
    k = r['C1']
    assert m.get(k, (r['t'],))[0] == r['t'], ('코드 하나가 두 지역', k)
    m[k] = (r['t'], r['n'], r['role'])
ALIAS = {'15350AC400H140_1': ('31280', '여주시', '별칭')}
key = {r['sigungu_cd']: r['key'] for r in csv.DictReader(open(CODES, encoding='utf-8-sig'))}
assert len(key) == 229

def num(s):
    return None if s.strip() in ('-', '', 'X', '...') else int(s)

gate = collections.OrderedDict(sources={}, unlinked=[], overlap=0, name_diff=[], odd_values=collections.Counter())
cell = {}
nat = {}
for y in YEARS:
    f = f'{H}/raw/kosis/DT_350007N_001_{y}.json'
    gate['sources'][os.path.basename(f)] = hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]
    for x in json.load(open(f)):
        assert x['PRD_DE'] == str(y)
        c1, sex, half, it, v = x['C1'], x['C2'], x['C4'], x['C3'], num(x['DT'])
        if v is None:
            gate['odd_values'][(x['DT'], it)] += 1
        if x['C1_NM'] == '계':
            nat[(y, sex, half, it)] = v
            continue
        info = m.get(c1) or ALIAS.get(c1)
        if info is None:
            if (c1, x['C1_NM']) not in gate['unlinked']:
                gate['unlinked'].append((c1, x['C1_NM']))
            continue
        code, name, role = info
        if name != x['C1_NM'] and (c1, x['C1_NM'], name) not in gate['name_diff']:
            gate['name_diff'].append((c1, x['C1_NM'], name))
        k = (code, y, sex, half, it)
        cell.setdefault(k, []).append((role, c1, v))

val = {}
for k, lst in cell.items():
    have = [t for t in lst if t[2] is not None]
    roles = {t[0] for t in have}
    if '일반구' in roles and roles - {'일반구'}:
        gate['overlap'] += 1
    val[k] = sum(t[2] for t in have) if have else None

codes = sorted(key)
S, HF = ('1', '2'), ('C01', 'C02')
g = lambda c, y, s, h, it: val.get((c, y, s, h, it))
z = lambda v: 0 if v is None else v

bad_id, dash_b04, dash_b03, missing_rows = [], 0, 0, []
for c in codes:
    for y in YEARS:
        for s in S:
            for h in HF:
                if (c, y, s, h, 'B01') not in val or g(c, y, s, h, 'B01') is None:
                    missing_rows.append((c, y, s, h)); continue
                lhs = g(c, y, s, h, 'B01')
                rhs = sum(z(g(c, y, s, h, i)) for i in ('B02', 'B03', 'B04', 'B05'))
                if lhs != rhs:
                    bad_id.append((c, y, s, h, lhs, rhs))
                dash_b04 += g(c, y, s, h, 'B04') is None
                dash_b03 += g(c, y, s, h, 'B03') is None
gate.update(identity_fail=bad_id[:20], identity_fail_n=len(bad_id), dash_b04_cells=dash_b04,
            dash_b03_cells=dash_b03, missing_cells=missing_rows[:20], missing_n=len(missing_rows))
assert not bad_id and not missing_rows and gate['overlap'] == 0

diff = {}
for y in YEARS:
    for s in S:
        for h in HF:
            for it in ITEMS:
                d = sum(z(g(c, y, s, h, it)) for c in codes) - z(nat.get((y, s, h, it)))
                if d:
                    diff[f'{y}-{s}-{h}-{it}'] = d
gate['district_minus_national'] = diff
for y in YEARS:
    for h in HF:
        for it in ITEMS:
            assert z(nat[(y, '1', h, it)]) + z(nat[(y, '2', h, it)]) == z(nat[(y, '0', h, it)])

rate = {(y, s, h, o): sum(z(nat[(y, s, h, i)]) for i in its) / nat[(y, s, h, 'B01')]
        for y in YEARS for s in S for h in HF
        for o, its in (('rec', ('B03', 'B04')), ('b03', ('B03',)), ('b04', ('B04',)))}
rows = []
for c in codes:
    for y in YEARS:
        r = dict(sigungu_cd=c, key=key[c], year=y)
        for suf, hs in (('', HF), ('_h1', ('C01',)), ('_h2', ('C02',))):
            r['n' + suf] = sum(g(c, y, s, h, 'B01') for s in S for h in hs)
            for o, its in (('rec', ('B03', 'B04')), ('b03', ('B03',)), ('b04', ('B04',))):
                if suf and o != 'rec':
                    continue
                r[o + suf] = sum(z(g(c, y, s, h, i)) for s in S for h in hs for i in its)
                r['E_' + o + suf] = sum(g(c, y, s, h, 'B01') * rate[(y, s, h, o)] for s in S for h in hs)
        assert r['rec'] == r['b03'] + r['b04'] == r['rec_h1'] + r['rec_h2']
        assert 0 < r['n'] and 0 <= r['rec'] < r['n']
        rows.append(r)
assert len(rows) == 1603
for y in YEARS:
    for o in ('rec', 'b03', 'b04'):
        rs = [r for r in rows if r['year'] == y]
        assert abs(sum(r[o] for r in rs) - sum(r['E_' + o] for r in rs)) < 1e-6

gate['national'] = {y: {o: sum(r[o] for r in rows if r['year'] == y) for o in ('n', 'rec', 'b03', 'b04')} for y in YEARS}
gate['national_by_half'] = {f'{y}{h}': {i: nat[(y, '0', h, i)] for i in ITEMS} for y in YEARS for h in HF}
gate['zero_b04_district_years'] = sum(r['b04'] == 0 for r in rows)
gate['min_n'] = min(r['n'] for r in rows)
by = {(r['sigungu_cd'], r['year']): r for r in rows}
gate['n_jumps_2x'] = [(key[c], y, by[(c, y - 1)]['n'], by[(c, y)]['n']) for c in codes for y in range(2019, 2025)
                      if not 0.5 < by[(c, y)]['n'] / by[(c, y - 1)]['n'] < 2]
gate['watch'] = {key[c]: [by[(c, y)]['n'] for y in YEARS] for c in codes
                 if any(w in key[c] for w in ('창원', '청주', '세종', '제주', '서귀포', '부천', '군위', '영월'))}
gate['odd_values'] = {f'{a}|{b}': n for (a, b), n in gate['odd_values'].items()}
os.makedirs(OUT, exist_ok=True)
with open(OUT + '/01_outcome.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(gate, open(OUT + '/01_gate.json', 'w'), ensure_ascii=False, indent=1)
print({k: gate[k] for k in ('unlinked', 'name_diff', 'overlap', 'identity_fail_n', 'dash_b03_cells', 'dash_b04_cells',
                            'missing_n', 'district_minus_national', 'zero_b04_district_years', 'min_n', 'n_jumps_2x')})
for y, v in gate['national'].items():
    print(y, v, round(v['rec'] / v['n'], 4), round(v['b03'] / v['n'], 4), round(v['b04'] / v['n'], 5))
for k, v in gate['national_by_half'].items():
    print(k, v['B01'], round(v['B03'] / v['B01'], 4), round(v['B04'] / v['B01'], 5), round(v['B05'] / v['B01'], 3))
