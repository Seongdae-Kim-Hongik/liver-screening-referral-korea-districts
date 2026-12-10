import csv, json, os, re, math, hashlib, collections, shutil
import numpy as np
import openpyxl

H = os.environ['PROJECT_ROOT']
B = H
PR = H + '/covariates'
KIT = H + '/kit'
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
COV, FLAG = PR + '/06_정정DB/공용공변량_v2.csv', PR + '/06_정정DB/공용공변량_v2_칸상태.csv'
assert sha(COV).startswith('adec47ba64bace12') and sha(FLAG).startswith('40e2de1b5d6d4c4d')
os.makedirs(B + '/키트/목록', exist_ok=True)

rd = lambda f: list(csv.DictReader(open(f, encoding='utf-8-sig')))
out = {(r['sigungu_cd'], int(r['year'])): r for r in rd(B + '/산출/01_outcome.csv')}
key = {r['sigungu_cd']: r['key'] for r in rd(PR + '/02_경계/DB_229코드.csv')}
codes = sorted(key)

def short(s):
    for a, z in (('서울', '서울시'), ('부산', '부산시'), ('대구', '대구시'), ('인천', '인천시'), ('광주', '광주시'),
                 ('대전', '대전시'), ('울산', '울산시'), ('세종', '세종시'), ('경기', '경기도'), ('강원', '강원도'),
                 ('충청북', '충청북도'), ('충북', '충청북도'), ('충청남', '충청남도'), ('충남', '충청남도'),
                 ('전라북', '전라북도'), ('전북', '전라북도'), ('전라남', '전라남도'), ('전남', '전라남도'),
                 ('경상북', '경상북도'), ('경북', '경상북도'), ('경상남', '경상남도'), ('경남', '경상남도'), ('제주', '제주도')):
        if s.startswith(a):
            return z
    raise ValueError(s)

norm = {}
for c, k in key.items():
    sd, nm = k.split('|')
    norm[(short(sd), nm.replace(' ', ''))] = c
PAIRS = [(('인천시', '미추홀구'), ('인천시', '남구')), (('대구시', '군위군'), ('경상북도', '군위군'))]
ALIAS = {**{a: b for a, b in PAIRS}, **{b: a for a, b in PAIRS}}

def find(sido, sgg):
    s, n = short(sido), (sgg or '').replace(' ', '')
    for cand in ((s, n), ALIAS.get((s, n))):
        if cand and cand in norm:
            return norm[cand]
    m = re.match(r'^(.+?시)(.+구)$', n)
    if m and (s, m.group(1)) in norm:
        return norm[(s, m.group(1))]
    if s == '세종시':
        c = [v for (a, _), v in norm.items() if a == '세종시']
        return c[0] if len(c) == 1 else None
    return None

wb = openpyxl.load_workbook(H + '/53/01_데이터/NHIS_15126846_age_screening.xlsx', read_only=True)
pers = collections.defaultdict(int)
natp = collections.defaultdict(int)
blank, unl = set(), collections.Counter()
for ws in wb.worksheets:
    y = int(ws.title)
    it = ws.iter_rows(values_only=True)
    h = [str(x).replace('_', '') for x in next(it)]
    ia = h.index('연령대(5세단위)') if '연령대(5세단위)' in h else h.index('연령')
    isx = h.index('성별코드') if '성별코드' in h else h.index('성별')
    iv = h.index('간암수검자수')
    for r in it:
        if r[0] is None:
            continue
        mm = re.match(r'\s*(\d+)', str(r[ia]))
        age = int(mm.group(1))
        if age < 40:
            assert not r[iv], r
            continue
        age = min(age, 85)
        sex = {'남자': '002', '여자': '003'}[str(r[isx]).strip()]
        c = find(str(r[1]), r[2])
        if c is None:
            unl[(r[1], r[2])] += 1
        v = r[iv]
        if v is None or str(v).strip() in ('', '-'):
            if c:
                blank.add((c, y))
            continue
        natp[(y, sex, age)] += int(v)
        if c:
            pers[(c, y, sex, age)] += int(v)

natc = collections.defaultdict(int)
for y in range(2020, 2025):
    for x in json.load(open(f'{B}/raw/kosis/DT_350007N_002_{y}.json')):
        if x['C3'] in ('B03', 'B04') and x['C2'] in ('002', '003') and x['C1_NM'] != '계':
            mm = re.match(r'\s*(\d+)', x['C1_NM'])
            natc[(y, x['C2'], min(int(mm.group(1)), 85))] += 0 if x['DT'] in ('-', '') else int(x['DT'])
for y in range(2020, 2025):
    a = sum(v for k, v in natc.items() if k[0] == y)
    z = sum(int(r['rec']) for k, r in out.items() if k[1] == y)
    assert a == z, ('002 연령합 != 001 시군구 합', y, a, z)

EB, have = {}, collections.defaultdict(int)
for (c, y, s, a), v in pers.items():
    have[(c, y)] += v
    EB[(c, y)] = EB.get((c, y), 0) + v * natc[(y, s, a)] / natp[(y, s, a)]
okB = {k for k in EB if k not in blank and have[k] > 0}

HYP = ['general_recipient_rate', 'university_graduate_share', 'high_risk_drinking', 'smoking_rate', 'obesity_rate',
       'clinics_per100k', 'walking_rate', 'moderate_pa_rate', 'public_sport_fac_per100k']
CTL = ['urban_population_share', 'physicians_per_1000', 'sex_ratio', 'fiscal_autonomy', 'pop80_share']
EXTRA = ['university_level_share_incl_enrolled', 'university_graduate_share_fixed2015', 'liver_suspected_share',
         'screening_uptake', 'fires_per_10000', 'hit_and_run_rate']
cov = {(r['sigungu_cd'], int(r['year'])): r for r in rd(COV) if 2018 <= int(r['year']) <= 2024}
keys = [(c, y) for y in range(2018, 2025) for c in codes]
assert all(k in cov and k in out for k in keys)
assert all(str(cov[k]['excluded']) in ('0', '0.0', '') for k in keys)
raw = {v: np.array([float(cov[k][v]) for k in keys]) for v in HYP + CTL + EXTRA}
assert all(np.isfinite(x).all() for x in raw.values())
Z = {v: (x - x.mean()) / x.std(ddof=1) for v, x in raw.items()}
SD = {v: dict(mean=float(x.mean()), sd=float(x.std(ddof=1))) for v, x in raw.items()}

def vif(names, mask=None):
    X = np.column_stack([Z[v] for v in names])
    if mask is not None:
        X = X[mask]
    return dict(zip(names, np.diag(np.linalg.inv(np.corrcoef(X, rowvar=False))).round(3).tolist()))

yr = np.array([k[1] for k in keys])
V_all = vif(CTL + HYP)
assert max(V_all.values()) <= 10, V_all
flags = collections.Counter()
for r in rd(FLAG):
    if 2018 <= int(r['year']) <= 2024 and r['variable'] in HYP + CTL + EXTRA and r['flag'] != '관측':
        flags[(r['variable'], r['year'], r['flag'])] += 1

area = {r['sigungu_cd']: int(r['area']) for r in rd(KIT + '/area_map_229.csv')}
sidos = sorted({c[:2] for c in codes})
logit = lambda p: math.log(p / (1 - p))
rows = []
for i, (c, y) in enumerate(keys):
    o = out[(c, y)]
    n = int(o['n'])
    d = dict(sigungu_cd=c, key=key[c], year=y, area=area[c], sido_year=sidos.index(c[:2]) * 7 + (y - 2018) + 1)
    for v in ('rec', 'b03', 'b04', 'n', 'rec_h1', 'n_h1', 'rec_h2', 'n_h2'):
        d[v] = int(o[v])
    for suf, E, N in (('rec', 'E_rec', n), ('b03', 'E_b03', n), ('b04', 'E_b04', n),
                      ('h1', 'E_rec_h1', int(o['n_h1'])), ('h2', 'E_rec_h2', int(o['n_h2']))):
        d['E_' + suf] = '%.12f' % float(o[E])
        d['off_' + suf] = '%.12f' % logit(float(o[E]) / N)
    b = (c, y) in okB
    d['E_B'] = '%.12f' % EB[(c, y)] if b else ''
    d['off_B'] = '%.12f' % logit(EB[(c, y)] / n) if b else ''
    d.update(r_all=1, r_noYW=int(key[c] != '강원도|영월군'), r_no2020=int(y != 2020), r_1822=int(y <= 2022),
             r_B=int(b), r_noJeju=int(c[:2] != '39'))
    for v in CTL + HYP + EXTRA:
        d['z_' + v] = '%.10f' % Z[v][i]
    rows.append(d)
assert sum(not r['r_noJeju'] for r in rows) == 14 and sum(not r['r_noYW'] for r in rows) == 7
K = B + '/키트'
with open(K + '/panel.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for f in ('area_map_229.csv', 'graph_593.graph'):
    shutil.copyfile(f'{KIT}/{f}', f'{K}/{f}')

zv = lambda l: ';'.join('z_' + v for v in l)
FULL = zv(HYP + CTL)
COLS = 'id,batch,group,role,family,y,ecol,ntcol,offcol,vars,struct,graph,rows,cpo,need_waic,timeout,note'.split(',')
M = []
def add(i, batch, group, role, family='betabinomial', y='rec', ecol='', ntcol='n', offcol='off_rec', vars=FULL,
        struct='main', rows='r_all', cpo=0, waic=1, note=''):
    if family in ('poisson', 'nbinomial'):
        ntcol = offcol = ''
        ecol = ecol or 'E_rec'
    M.append(dict(id=i, batch=batch, group=group, role=role, family=family, y=y, ecol=ecol, ntcol=ntcol,
                  offcol=offcol, vars=vars, struct=struct, graph='g593', rows=rows, cpo=cpo, need_waic=waic,
                  timeout=0, note=note))

add('M0', 'main', '', '주모형', cpo=1, note='beta-binomial, sex x half E, controls+hypotheses')
add('L_bin', 'lik', '', '비교용 우도', family='binomial', cpo=1)
add('L_binT1', 'lik', '', '비교용 우도', family='binomial', struct='typeI', cpo=1)
add('L_nb', 'lik', '', '비교용 우도', family='nbinomial')
for v in HYP:
    add('A1_' + v, 'alt', '대안', '대안', vars=zv([v] + CTL), note='one hypothesis + controls')
for s in ('icar', 'iid', 'rw2', 'ar1', 'sidoyear'):
    add('A2_' + s, 'alt', '대안', '대안', struct=s)
S = [('S_noYW', dict(rows='r_noYW')), ('S_no2020', dict(rows='r_no2020')), ('S_1822', dict(rows='r_1822')),
     ('S_EB', dict(rows='r_B', offcol='off_B')), ('S_EAonB', dict(rows='r_B')),
     ('S_h1', dict(y='rec_h1', ntcol='n_h1', offcol='off_h1')), ('S_h2', dict(y='rec_h2', ntcol='n_h2', offcol='off_h2')),
     ('S_edu_incl', dict(vars=FULL.replace('z_university_graduate_share', 'z_university_level_share_incl_enrolled'))),
     ('S_edu_2015', dict(vars=FULL.replace('z_university_graduate_share', 'z_university_graduate_share_fixed2015'))),
     ('S_liver', dict(vars=FULL + ';z_liver_suspected_share')),
     ('S_uptake', dict(vars=FULL + ';z_screening_uptake'))]
for i, kw in S:
    add(i, 'sens', '민감도', '민감도', **kw)
AGESEX = zv(['sex_ratio', 'pop80_share'])
for o, tag in (('rec', ''), ('b03', '_b03'), ('b04', '_b04')):
    kw = dict(y=o, offcol='off_' + o)
    if tag:
        add('O' + tag, 'out', '', '구조', cpo=1, note='secondary outcome, full set', **kw)
        add('O' + tag + '_1822', 'out', '', '구조', rows='r_1822', note='secondary outcome, 2018-2022', **kw)
    add('V_agesex' + tag, 'var', '', '구조', vars=AGESEX, note='age/sex composition only', **kw)
    add('V_ctrl' + tag, 'var', '', '구조', vars=zv(CTL), note='controls only', **kw)
for s in ('KH2', 'KH3', 'KH4', 'nospatial'):
    add('K_' + s, 'kh', '', '구조', struct=s, waic=1)
for v in ('fires_per_10000', 'hit_and_run_rate'):
    add('N_' + v, 'neg', '', '음성대조', vars=FULL + ';z_' + v)
add('S_noJeju', 'last', '민감도', '민감도', rows='r_noJeju')
with open(K + '/models.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=COLS); w.writeheader(); w.writerows(M)

grp = collections.Counter(m['group'] for m in M if m['group'])
cfg = dict(ho='study', mock=False, panel='panel.csv', models='models.csv', area_map='area_map_229.csv',
           graphs=dict(g593='graph_593.graph'), n_area=229, year_start=2018, n_time=7, base_rows='r_all',
           base_n_rows=1603, main_id='M0', hyp_vars=['z_' + v for v in HYP], control_vars=['z_' + v for v in CTL],
           group_denominators=dict(grp), criteria=dict(credible_same_min=[8, 10], same_direction_min=[8, 10]),
           extra_files=['../02_사양_고정.md', '../스크립트/01_build_outcome.py', '../스크립트/02_panel_spec.py',
                        '../산출/01_outcome.csv', '../산출/01_gate.json', '../산출/02_panel_log.json'])
json.dump(cfg, open(K + '/config.json', 'w'), ensure_ascii=False, indent=1)

ratio = [EB[k] / float(out[k]['E_rec']) for k in okB]
log = dict(cov_sha=sha(COV)[:16], flag_sha=sha(FLAG)[:16], nhis_unlinked={f'{a} {b}': n for (a, b), n in unl.items()},
           nhis_blank_district_years=len(blank), B_rows=len(okB), B_dropped=1145 - len(okB),
           B_dropped_list=sorted((key[c], y) for c, y in set(keys) - okB if y >= 2020),
           EB_over_EA=dict(min=min(ratio), median=float(np.median(ratio)), max=max(ratio)),
           vif_all=V_all, vif_by_year_max={int(y): max(vif(CTL + HYP, yr == y).values()) for y in range(2018, 2025)},
           filled_cells={'|'.join(k): n for k, n in sorted(flags.items())}, scale=SD,
           n_models=len(M), denominators=dict(grp))
json.dump(log, open(B + '/산출/02_panel_log.json', 'w'), ensure_ascii=False, indent=1)
print({k: log[k] for k in ('nhis_unlinked', 'nhis_blank_district_years', 'B_rows', 'B_dropped', 'EB_over_EA',
                           'vif_all', 'vif_by_year_max', 'n_models', 'denominators')})
fc = collections.Counter()
for (v, y, f), n in flags.items():
    fc[(v, f)] += n
print(dict(fc))
