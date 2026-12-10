"""기준선 실험 (12/4): 영어 텍스트에서 네 방식의 시간만 잰다.

make baseline  ->  results/baseline.csv + 화면에 표

- 텍스트: 모비 딕 앞 n글자, n = 1천, 1만, 10만
- 패턴: 텍스트에서 무작위로 잘라 낸 3개, 길이 m = 4, 16, 64
- 패턴마다 5번 재서 중앙값, 다시 패턴 3개의 중앙값
- 재는 동안 gc를 끄고, 반복마다 방식 순서를 섞고, 매번 정답과 비교
"""

import csv
import gc
import os
import random
import statistics
import time
from pathlib import Path

import inputs
import search

ROOT = Path(__file__).resolve().parents[1]
NS = [1_000, 10_000, 100_000]
MS = [4, 16, 64]
PATTERNS = 3
REPS = 5


def reference(text, pattern):
    return [i for i in range(len(text) - len(pattern) + 1) if text.startswith(pattern, i)]


def time_once(fn, text, pattern):
    gc.collect()
    gc.disable()
    t0 = time.perf_counter_ns()
    out = fn(text, pattern)
    t1 = time.perf_counter_ns()
    gc.enable()
    return t1 - t0, out


def main():
    rng = random.Random(1)
    rows = []
    for n in NS:
        text = inputs.english_text(n)
        for m in MS:
            for pid, pattern in enumerate(inputs.patterns_for(text, m, PATTERNS)):
                want = reference(text, pattern)
                for rep in range(REPS):
                    order = list(search.ALGORITHMS)
                    rng.shuffle(order)
                    for algo in order:
                        ns, out = time_once(search.ALGORITHMS[algo], text, pattern)
                        if out != want:
                            raise SystemExit(f"WRONG: {algo} n={n} m={m} {pattern!r}")
                        rows.append({"n": n, "m": m, "pattern": pid, "algo": algo, "rep": rep, "ns": ns})
    out_dir = ROOT / os.environ.get("RESULTS_DIR", "results")
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "baseline.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # 패턴마다 중앙값 -> 패턴들 중앙값 (ms)
    per = {}
    for r in rows:
        per.setdefault((r["n"], r["m"], r["algo"], r["pattern"]), []).append(r["ns"])
    med = {}
    for (n, m, algo, _), v in per.items():
        med.setdefault((n, m, algo), []).append(statistics.median(v))
    print(f"{'n':>8} {'m':>4} " + " ".join(f"{a:>12}" for a in search.ALGORITHMS) + "   KMP/단순")
    for n in NS:
        for m in MS:
            t = {a: statistics.median(med[(n, m, a)]) / 1e6 for a in search.ALGORITHMS}
            print(f"{n:>8,} {m:>4} " + " ".join(f"{t[a]:>10.3f}ms" for a in search.ALGORITHMS)
                  + f"   {t['kmp'] / t['brute_force']:.2f}")


if __name__ == "__main__":
    main()
