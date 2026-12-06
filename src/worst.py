"""최악 입력 실험 (12/6). 재기 전에 예측부터 한다.

  python3 src/worst.py predict   # 비교 횟수를 세고 12/5 비용 모형으로 시간 예측 -> results/worst_pred.csv
  python3 src/worst.py measure   # 실제 시간 -> results/worst.csv
  python3 src/worst.py compare   # 예측과 실제 비교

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["predict", "measure", "compare"])
    args = ap.parse_args()
    {"predict": predict, "measure": measure, "compare": compare}[args.which]()


if __name__ == "__main__":
    main()
