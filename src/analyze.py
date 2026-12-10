"""본 실험 결과 정리 (12/5~). results/main.csv, count.csv를 읽어서

  results/summary.csv      조건(텍스트, n, m, 방식)마다 시간 중앙값과 비교 횟수
  results/cost_model.json  방식마다 "시간 ≈ a × 위치 수 + b × 비교 횟수"를 맞춘 값

을 만들고 주요 표를 출력한다.

  python3 src/analyze.py

- 시간: 패턴마다 10회의 중앙값 → 패턴 5개의 중앙값
- 비교 횟수, 위치 수: 패턴 5개의 중앙값 (같은 입력이면 매번 같으므로 1회만 셈)
- 위치 수(windows): 패턴을 맞대 본 위치 수. KMP는 읽은 텍스트 글자 수
- 비용 모형은 n = 100만인 12개 조건(텍스트 3종 × m 4종)에 절편 없이 최소제곱으로 맞춘다
"""

import csv
import json
import os
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# 결과 폴더. 보통은 results/, 재현 실행(make reproduce)은 RESULTS_DIR=results/codespaces
RESULTS = ROOT / os.environ.get("RESULTS_DIR", "results")

ORDER = ["brute_force", "kmp", "boyer_moore", "boyer_moore_bc", "rabin_karp"]
SHORT = {"brute_force": "단순", "kmp": "KMP", "boyer_moore": "BM",
         "boyer_moore_bc": "BM(나쁜문자)", "rabin_karp": "RK"}
KINDS = ["english", "dna", "binary"]
MODEL_N = 1_000_000


def load():
    per_pattern = defaultdict(list)
    with open(RESULTS / "main.csv", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["kind"], int(r["n"]), int(r["m"]), r["algo"], int(r["pattern"]))
            per_pattern[key].append(int(r["ns"]))
    times = defaultdict(list)
    for (kind, n, m, algo, _), v in per_pattern.items():
        times[(kind, n, m, algo)].append(st.median(v))

    counts = defaultdict(lambda: defaultdict(list))
    with open(RESULTS / "count.csv", newline="") as f:
        for r in csv.DictReader(f):
            key = (r["kind"], int(r["n"]), int(r["m"]), r["algo"])
            for field in ("cmp", "pre", "windows", "spurious"):
                if r.get(field) not in (None, ""):
                    counts[key][field].append(int(r[field]))

    rows = []
    for key in sorted(times, key=lambda k: (KINDS.index(k[0]), k[1], k[2], ORDER.index(k[3]))):
        c = counts[key]
        rows.append({"kind": key[0], "n": key[1], "m": key[2], "algo": key[3],
                     "ns": st.median(times[key]),
                     "cmp": st.median(c["cmp"]), "pre": st.median(c["pre"]),
                     "windows": st.median(c["windows"]),
                     "spurious": st.median(c["spurious"]) if c["spurious"] else ""})
    return rows


def fit(points):
    """y ≈ a·x1 + b·x2 (절편 없음). 정규방정식을 직접 푼다. 반환: a, b, R²"""
    s11 = sum(x1 * x1 for x1, _, _ in points)
    s22 = sum(x2 * x2 for _, x2, _ in points)
    s12 = sum(x1 * x2 for x1, x2, _ in points)
    s1y = sum(x1 * y for x1, _, y in points)
    s2y = sum(x2 * y for _, x2, y in points)
    det = s11 * s22 - s12 * s12
    a = (s1y * s22 - s2y * s12) / det
    b = (s2y * s11 - s1y * s12) / det
    ys = [y for _, _, y in points]
    mean = st.mean(ys)
    ss_res = sum((y - (a * x1 + b * x2)) ** 2 for x1, x2, y in points)
    ss_tot = sum((y - mean) ** 2 for y in ys)
    return a, b, 1 - ss_res / ss_tot


def correlation(xs, ys):
    mx, my = st.mean(xs), st.mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5
    return num / den


def main():
    rows = load()
    with open(RESULTS / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    by = {(r["kind"], r["n"], r["m"], r["algo"]): r for r in rows}
    ms = sorted({r["m"] for r in rows})

    print(f"시간 (ms), n = {MODEL_N:,}")
    for kind in KINDS:
        print(f"  {kind}")
        for m in ms:
            line = "  ".join(f"{SHORT[a]} {by[(kind, MODEL_N, m, a)]['ns'] / 1e6:6.1f}" for a in ORDER)
            print(f"    m={m:<4d} {line}")

    print(f"\n텍스트 한 글자당 비교 횟수, n = {MODEL_N:,}")
    for kind in KINDS:
        print(f"  {kind}")
        for m in ms:
            line = "  ".join(f"{SHORT[a]} {by[(kind, MODEL_N, m, a)]['cmp'] / MODEL_N:5.3f}" for a in ORDER)
            print(f"    m={m:<4d} {line}")

    model = {}
    pts_all = []
    print(f"\n비용 모형: 시간 ≈ a × 위치 수 + b × 비교 횟수 (n = {MODEL_N:,}, 조건 12개)")
    for algo in ORDER:
        pts = [(by[(k, MODEL_N, m, algo)]["windows"], by[(k, MODEL_N, m, algo)]["cmp"],
                by[(k, MODEL_N, m, algo)]["ns"]) for k in KINDS for m in ms]
        pts_all += pts
        a, b, r2 = fit(pts)
        model[algo] = {"ns_per_window": round(a, 1), "ns_per_cmp": round(b, 1), "r2": round(r2, 3)}
        print(f"  {SHORT[algo]:12s} a = {a:6.1f} ns/위치  b = {b:6.1f} ns/비교  R² = {r2:.3f}")
    corr = correlation([p[1] for p in pts_all], [p[2] for p in pts_all])
    print(f"  (다섯 방식을 모두 모았을 때 비교 횟수와 시간의 상관계수 = {corr:.2f})")

    with open(RESULTS / "cost_model.json", "w") as f:
        json.dump({"fit_on": {"n": MODEL_N, "kinds": KINDS, "ms": ms}, "model": model,
                   "corr_time_cmp_all": round(corr, 3)}, f, ensure_ascii=False, indent=2)
    print("\n-> results/summary.csv, results/cost_model.json")


if __name__ == "__main__":
    main()
