import csv, json, os, math
import numpy as np
from scipy.stats import spearmanr, pearsonr

B = os.environ['PROJECT_ROOT']
rd = lambda f: list(csv.DictReader(open(f, encoding='utf-8-sig')))
out = rd(B + '/산출/01_outcome.csv')
codes = sorted({r['sigungu_cd'] for r in out})
key = {r['sigungu_cd']: r['key'] for r in out}
Y = list(range(2018, 2025))
by = {(r['sigungu_cd'], int(r['year'])): r for r in out}
N = {}

c = 0.6744897501960817 * math.sqrt(2)
sd = {r['id']: r for r in rd(B + '/산출/05_district_sd.csv')}
eff = {}
for r in rd(B + '/산출/05_district_effects.csv'):
    eff.setdefault(r['id'], []).append(float(r['mean']))
N['district_sd'] = {i: dict(sd=float(r['sd']), sd_lo=float(r['sd_lo']), sd_hi=float(r['sd_hi']),
                            mor=math.exp(c * float(r['sd'])), mor_lo=math.exp(c * float(r['sd_lo'])),
                            mor_hi=math.exp(c * float(r['sd_hi'])), phi=float(r['phi']), rho=float(r['rho']),
                            p90_p10=float(math.exp(np.percentile(eff[i], 90) - np.percentile(eff[i], 10))))
                    for i, r in sd.items()}
N['explained'] = {}
for o, tag in (('rec', ''), ('b03', '_b03'), ('b04', '_b04')):
    full = 'M0' if o == 'rec' else 'O' + tag
    a = float(sd['V_agesex' + tag]['sd']) ** 2
    N['explained'][o] = dict(ctrl=1 - float(sd['V_ctrl' + tag]['sd']) ** 2 / a, full=1 - float(sd[full]['sd']) ** 2 / a)

N['persistence'] = {}
for o in ('rec', 'b03', 'b04'):
    oe = np.array([[int(by[(c_, y)][o]) / float(by[(c_, y)]['E_' + o]) for y in Y] for c_ in codes])
    rho = [float(spearmanr(oe[:, i], oe[:, i + 1]).correlation) for i in range(6)]
    stay = []
    for i in range(6):
        t = set(np.argsort(-oe[:, i], kind='stable')[:46]); u = set(np.argsort(-oe[:, i + 1], kind='stable')[:46])
        stay.append(len(t & u) / 46)
    top_all = int(sum(all(j in set(np.argsort(-oe[:, i], kind='stable')[:46]) for i in range(7)) for j in range(229)))
    N['persistence'][o] = dict(spearman=rho, spearman_mean=float(np.mean(rho)), stay_top=stay,
                               stay_top_mean=float(np.mean(stay)), top_every_year=top_all,
                               spearman_first_last=float(spearmanr(oe[:, 0], oe[:, 6]).correlation))

rng = np.random.default_rng(53)
N['agreement'] = {}
for name, a, b in (('full', 'O_b03', 'O_b04'), ('agesex', 'V_agesex_b03', 'V_agesex_b04'),
                   ('y1822', 'O_b03_1822', 'O_b04_1822')):
    x, y = np.array(eff[a]), np.array(eff[b])
    idx = rng.integers(0, 229, size=(10000, 229))
    bp = [np.corrcoef(x[i], y[i])[0, 1] for i in idx]
    bs = [spearmanr(x[i], y[i]).correlation for i in idx]
    tx, ty = set(np.argsort(-x)[:46]), set(np.argsort(-y)[:46])
    N['agreement'][name] = dict(pearson=float(pearsonr(x, y)[0]), pearson_ci=np.percentile(bp, [2.5, 97.5]).tolist(),
                                spearman=float(spearmanr(x, y).correlation),
                                spearman_ci=np.percentile(bs, [2.5, 97.5]).tolist(), top_fifth_both=len(tx & ty))

N['funnel'] = {}
rows = []
for o in ('rec', 'b03', 'b04'):
    O = np.array([sum(int(by[(c_, y)][o]) for y in Y) for c_ in codes], float)
    E = np.array([sum(float(by[(c_, y)]['E_' + o]) for y in Y) for c_ in codes])
    n = np.array([sum(int(by[(c_, y)]['n']) for y in Y) for c_ in codes], float)
    V = E * (1 - E / n)
    z = (O - E) / np.sqrt(V)
    lo, hi = np.percentile(z, [10, 90])
    phi = float(np.mean(np.clip(z, lo, hi) ** 2))
    zz = z / math.sqrt(max(phi, 1))
    N['funnel'][o] = dict(phi=phi, out95_hi=int((zz > 1.96).sum()), out95_lo=int((zz < -1.96).sum()),
                          out998_hi=int((zz > 3.09).sum()), out998_lo=int((zz < -3.09).sum()),
                          oe_min=float((O / E).min()), oe_max=float((O / E).max()),
                          oe_p10=float(np.percentile(O / E, 10)), oe_p90=float(np.percentile(O / E, 90)),
                          raw_p_min=float((O / n).min()), raw_p_max=float((O / n).max()), raw_p_median=float(np.median(O / n)))
    rows += [dict(outcome=o, sigungu_cd=c_, key=key[c_], O=int(O[i]), E=E[i], n=int(n[i]), z_adj=zz[i])
             for i, c_ in enumerate(codes)]
with open(B + '/산출/05_funnel.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(N, open(B + '/산출/05_derived.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(N, ensure_ascii=False)[:5000])
