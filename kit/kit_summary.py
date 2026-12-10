import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_common import *
import kit_check
root = os.path.abspath(sys.argv[1]); C = config(root); J = lambda f: os.path.join(root, f)
if not os.path.isfile(J(DONE)): die(97, "완료 기록이 없음")
bad, z = kit_check.complete(root, C)
if bad or z != kit_check.js(J(DONE)): die(97, "완료 기록과 지금 상태가 다름")
if not C["mock"]: allowed(root, "summary", sha(J(DONE)))
if os.path.exists(J("요약")): die(94, "이미 집계함")
M = rd(J(FROZEN[0])); OK = {m["id"] for m in M if z["status"][m["id"]]["status"] == "OK"}; main = C["main_id"]; crit = C["criteria"]
X = {i: {r["variable"]: {k: float(r[k]) for k in ("mean", "sd", "lo", "hi")} for r in rd(J("결과/%s/fixed.csv" % i))} for i in OK}
sign = lambda v: (v > 0) - (v < 0)
S0 = {v: sign(X[main][v]["mean"]) for v in X[main]}
def row(i, v):
    x = X[i][v]; return dict(x, credible=int(credible(x["lo"], x["hi"])), same_direction=int(S0[v] != 0 and sign(x["mean"]) == S0[v]) if v in S0 else "", irr=math.exp(x["mean"]), irr_lo=math.exp(x["lo"]), irr_hi=math.exp(x["hi"]))
R = [dict(id=m["id"], role=m["role"], group=m["group"], variable=v, **row(m["id"], v)) for m in M if m["id"] in OK for v in m["vars"].split(";")]
B = []
for r0 in rd(J(FROZEN[2])):
    g, v, n = r0["group"], r0["variable"], int(r0["n_models"]); q = [r for r in R if r["group"] == g and r["variable"] == v]
    if len(q) != n: die(97, "%s %s: 모형 수가 고정한 분모와 다름" % (g, v))
    c = sum(r["credible"] for r in q); s = sum(r["same_direction"] for r in q); k = sum(r["credible"] * r["same_direction"] for r in q)
    B.append(dict(group=g, variable=v, n_models=n, n_credible=c, n_same_direction=s, n_credible_same=k, n_credible_not_same=c - k, main_credible=row(main, v)["credible"],
                  meets="해당 없음" if n == 0 else int(judge(k, n, crit["credible_same_min"]) and judge(s, n, crit["same_direction_min"]))))
W = []
for m in M:
    i = m["id"]; f = rd(J("결과/%s/fit.csv" % i))[0] if i in OK else dict(waic="", p_eff="")
    W.append(dict(id=i, role=m["role"], family=m["family"], struct=m["struct"], rows=m["rows"], waic=f["waic"], p_eff=f["p_eff"], status="성공" if i in OK else "적합 실패: " + z["status"][i]["reason"], safe_lines=z["status"][i]["safe_lines"]))
Q = []
for m in M:
    if m["cpo"] != "1" or m["id"] not in OK: continue
    fl = lambda t: float(t) if t not in ("NA", "NaN", "") else math.nan
    c = [(fl(r["cpo"]), fl(r["pit"]), fl(r["failure"])) for r in rd(J("결과/%s/cpo.csv" % m["id"]))]
    good = [(a, b) for a, b, f in c if math.isfinite(a) and a > 0 and math.isfinite(b) and f == 0]; u = [min(max(b - a / 2, 0.0), 1.0) for a, b in good]
    Q.append(dict(id=m["id"], n_rows=len(c), n_used=len(good), n_failure_or_missing=len(c) - len(good), mean_neg_log_cpo=-sum(math.log(a) for a, _ in good) / len(good) if good else "", **{"pit_bin%02d" % (b + 1): sum(min(int(t * 10), 9) == b for t in u) for b in range(10)}))
os.mkdir(J("요약")); cols = lambda r: list(r[0])
wr(J("요약/주모형.csv"), [r for r in R if r["id"] == main], cols(R)); wr(J("요약/모형별_계수.csv"), R, cols(R))
if B: wr(J("요약/강건성_개수.csv"), B, cols(B))
wr(J("요약/적합도_전체.csv"), W, cols(W)); wr(J("요약/비교용우도.csv"), [w for w in W if w["id"] == main or w["role"] == LIK], cols(W))
wr(J("요약/예측점검_CPO_PIT.csv"), Q, cols(Q))
print("집계 저장: 모형 %d개(성공 %d), 판정 %d줄. 값은 출력하지 않음" % (len(M), len(OK), len(B)))
