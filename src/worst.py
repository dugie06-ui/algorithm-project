"""최악 입력 실험 (12/6). 재기 전에 예측부터 한다.

  python3 src/worst.py predict   # 비교 횟수를 세고 12/5 비용 모형으로 시간 예측 -> results/worst_pred.csv
  python3 src/worst.py measure   # 실제 시간 -> results/worst.csv
  python3 src/worst.py compare   # 예측과 실제 비교
  python3 src/worst.py refit     # 결과를 보고 고친 모형 -> results/cost_model_v2.json

- 입력: w1 = a…a에서 a…ab, w3 = a…a에서 a…a (src/inputs.py)
- n = 1만, 10만 / m = 4, 16, 64, 256 / 10회 중앙값
  단순 비교는 비교를 n·m번 하므로, n = 100만에 m = 256이면 한 번에 10초가 넘게 걸려 뺐다
- 예측 = a × 위치 수 + b × 비교 횟수 (a, b는 results/cost_model.json, 12/5 본 실험 n = 100만으로 맞춘 값)
- 라빈-카프: 12/5 실험에서 비교를 거의 안 해서 모형이 비교당 비용을 모른다 (b < 0).
  식 그대로(pred_ns)와, 확인 반복이 같은 단순 비교의 b를 빌린 값(pred_ns_borrow)을 둘 다 적는다.
"""

import argparse
import csv
import json
import random
import statistics as st

import bench
import inputs

CFG = {"kinds": ["w1", "w3"], "ns": [10_000, 100_000], "ms": [4, 16, 64, 256], "reps": 10}
ORDER = ["brute_force", "kmp", "boyer_moore", "boyer_moore_bc", "rabin_karp"]
SHORT = {"brute_force": "단순", "kmp": "KMP", "boyer_moore": "BM",
         "boyer_moore_bc": "BM(나쁜문자)", "rabin_karp": "RK"}


def cases():
    for kind in CFG["kinds"]:
        for n in CFG["ns"]:
            for m in CFG["ms"]:
                text, pattern = inputs.worst_case(kind, n, m)
                yield kind, n, m, text, pattern, bench.reference(text, pattern)


def predict():
    model = json.loads((bench.RESULTS / "cost_model.json").read_text())["model"]
    rows = []
    for kind, n, m, text, pattern, want in cases():
        for algo in ORDER:
            out, c = bench.COUNTED[algo](text, pattern)
            if out != want:
                raise SystemExit(f"WRONG: counted {algo} {kind} n={n} m={m}")
            a, b = model[algo]["ns_per_window"], model[algo]["ns_per_cmp"]
            pred = a * c["windows"] + b * c["cmp"]
            if algo == "rabin_karp":
                borrow = a * c["windows"] + model["brute_force"]["ns_per_cmp"] * c["cmp"]
            else:
                borrow = pred
            rows.append({"kind": kind, "n": n, "m": m, "algo": algo, "matches": len(want),
                         "windows": c["windows"], "cmp": c["cmp"],
                         "pred_ns": round(pred), "pred_ns_borrow": round(borrow)})
    bench.save("worst_pred", rows, {**CFG, "model": "results/cost_model.json"})


def measure():
    rng = random.Random(6)
    rows = []
    for kind, n, m, text, pattern, want in cases():
        for rep in range(CFG["reps"]):
            order = list(ORDER)
            rng.shuffle(order)
            for algo in order:
                ns, out = bench.time_once(bench.TIMED[algo], text, pattern)
                if out != want:
                    raise SystemExit(f"WRONG: {algo} {kind} n={n} m={m}")
                rows.append({"kind": kind, "n": n, "m": m, "algo": algo, "rep": rep, "ns": ns})
        print(f"worst {kind} n={n:>7,} m={m:<3d} done", flush=True)
    bench.save("worst", rows, CFG)


def compare():
    pred = {}
    with open(bench.RESULTS / "worst_pred.csv", newline="") as f:
        for r in csv.DictReader(f):
            pred[(r["kind"], int(r["n"]), int(r["m"]), r["algo"])] = r
    times = {}
    with open(bench.RESULTS / "worst.csv", newline="") as f:
        for r in csv.DictReader(f):
            times.setdefault((r["kind"], int(r["n"]), int(r["m"]), r["algo"]), []).append(int(r["ns"]))
    errs = {}
    for kind in CFG["kinds"]:
        for n in CFG["ns"]:
            print(f"\n{kind} n = {n:,}  (실제 ms / 예측 ms / 오차)")
            for m in CFG["ms"]:
                cells = []
                for algo in ORDER:
                    key = (kind, n, m, algo)
                    real = st.median(times[key])
                    p = int(pred[key]["pred_ns"])
                    err = (p - real) / real
                    errs[key] = err
                    cell = f"{SHORT[algo]} {real / 1e6:7.1f} / {p / 1e6:7.1f} / {err * 100:+5.0f}%"
                    if algo == "rabin_karp" and pred[key]["pred_ns_borrow"] != pred[key]["pred_ns"]:
                        pb = int(pred[key]["pred_ns_borrow"])
                        cell += f" (빌린 b: {pb / 1e6:.1f} / {(pb - real) / real * 100:+.0f}%)"
                    cells.append(cell)
                print(f"  m={m:<4d}" + " | ".join(cells))
    for n in CFG["ns"]:
        sel = [abs(e) for k, e in errs.items() if k[1] == n and not (k[0] == "w3" and k[3] == "rabin_karp")]
        within = sum(e <= 0.10 for e in sel)
        print(f"\nn = {n:,}: 10% 안쪽 {within}/{len(sel)} (라빈-카프 w3 빼고), 오차 중앙값 {st.median(sel) * 100:.0f}%")


def refit():
    """고친 모형 (12/6).

    최악 입력에서 단순 비교, BM 두 종류, 라빈-카프 모두 비교 한 번에 42~44 ns로 같았다
    (안쪽 반복이 같은 모양). 그래서 비교당 비용 b는 모든 방식에 공통으로 두고,
    위치당 비용 a만 방식마다 12/5 본 실험(n = 100만)으로 다시 맞춘다.
    b는 비교가 대부분인 조건(n = 10만, m ≥ 64, 비교 ≥ 0.9·n·m)의 시간 ÷ 비교 횟수의 중앙값.
    b를 오늘 결과로 정했으므로 최악 입력 오차는 참고용이고, 진짜 시험은 12/7 새 실험이다.
    """
    pred = {}
    with open(bench.RESULTS / "worst_pred.csv", newline="") as f:
        for r in csv.DictReader(f):
            pred[(r["kind"], int(r["n"]), int(r["m"]), r["algo"])] = r
    times = {}
    with open(bench.RESULTS / "worst.csv", newline="") as f:
        for r in csv.DictReader(f):
            times.setdefault((r["kind"], int(r["n"]), int(r["m"]), r["algo"]), []).append(int(r["ns"]))
    times = {k: st.median(v) for k, v in times.items()}
    per_cmp = [times[k] / int(r["cmp"]) for k, r in pred.items()
               if k[1] == 100_000 and k[2] >= 64 and int(r["cmp"]) >= 0.9 * k[1] * k[2]]
    b = st.median(per_cmp)

    summary = []
    with open(bench.RESULTS / "summary.csv", newline="") as f:
        for r in csv.DictReader(f):
            if int(r["n"]) == 1_000_000:
                summary.append(r)
    model = {}
    print(f"공통 비교당 비용 b = {b:.1f} ns (조건 {len(per_cmp)}개, {min(per_cmp):.1f}~{max(per_cmp):.1f})")
    print("방식별 위치당 비용 a, 12/5 본 실험 오차, 최악 입력 오차(참고)")
    for algo in ORDER:
        pts = [(float(r["windows"]), float(r["cmp"]), float(r["ns"])) for r in summary if r["algo"] == algo]
        a = sum(w * (t - b * c) for w, c, t in pts) / sum(w * w for w, _, _ in pts)
        err_main = [abs(a * w + b * c - t) / t for w, c, t in pts]
        err_worst = [(a * int(r["windows"]) + b * int(r["cmp"]) - times[k]) / times[k]
                     for k, r in pred.items() if k[3] == algo]
        model[algo] = {"ns_per_window": round(a, 1), "ns_per_cmp": round(b, 1),
                       "main_err_median": round(st.median(err_main), 3),
                       "worst_err_median": round(st.median([abs(e) for e in err_worst]), 3)}
        print(f"  {SHORT[algo]:12s} a = {a:6.1f} ns  본 실험 오차 중앙 {st.median(err_main) * 100:4.1f}% "
              f"최대 {max(err_main) * 100:4.1f}%  최악 입력 오차 중앙 {st.median([abs(e) for e in err_worst]) * 100:3.0f}% "
              f"({min(err_worst) * 100:+.0f}~{max(err_worst) * 100:+.0f}%)")
    (bench.RESULTS / "cost_model_v2.json").write_text(json.dumps(
        {"note": "b는 모든 방식 공통 (12/6 최악 입력), a는 12/5 본 실험 n = 100만으로 맞춤",
         "b_common_ns": round(b, 1), "model": model}, ensure_ascii=False, indent=2))
    print("-> results/cost_model_v2.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["predict", "measure", "compare", "refit"])
    args = ap.parse_args()
    {"predict": predict, "measure": measure, "compare": compare, "refit": refit}[args.which]()


if __name__ == "__main__":
    main()
