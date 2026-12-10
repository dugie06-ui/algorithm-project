"""본 실험 (12/5~). 결과는 results/<실험>.csv, 실행 환경은 results/<실험>.env.json

  python3 src/bench.py main          # 시간
  python3 src/bench.py count         # 비교 횟수
  python3 src/bench.py all           # 둘 다
  python3 src/bench.py all --quick   # 작게 (확인용, results/*_quick.csv에 따로 저장)

- 텍스트: 영어(모비 딕), 무작위 DNA, 무작위 이진 / n = 1천~100만 / m = 4, 16, 64, 256
- 패턴: 텍스트에서 무작위로 잘라 낸 5개, 시간은 패턴마다 10회 (12/4에 흔들림을 보고 늘림)
- 재는 동안 gc 끄고, 반복마다 순서 섞고, 매번 정답과 비교
"""

import argparse
import csv
import gc
import json
import os
import platform
import random
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import counted
import inputs
import search

ROOT = Path(__file__).resolve().parents[1]
# 결과 폴더. 보통은 results/, 재현 실행(make reproduce)은 RESULTS_DIR=results/codespaces
RESULTS = ROOT / os.environ.get("RESULTS_DIR", "results")

FULL = {"kinds": ["english", "dna", "binary"], "ns": [1_000, 10_000, 100_000, 1_000_000],
        "ms": [4, 16, 64, 256], "patterns": 5, "reps": 10}
QUICK = {**FULL, "ns": [1_000, 10_000], "patterns": 2, "reps": 2}

TIMED = {**search.ALGORITHMS, **search.EXTRA}
COUNTED = {**counted.ALGORITHMS, **counted.EXTRA}


def environment(cfg):
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        commit = ""
    cpu = platform.processor()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {"time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "python": sys.version.split()[0], "platform": platform.platform(), "cpu": cpu,
            "git_commit": commit or "(unknown)", "settings": cfg}


def save(name, rows, cfg):
    if cfg.get("quick"):
        name += "_quick"  # 확인용 실행이 본 결과 파일을 덮어쓰지 않게
    RESULTS.mkdir(parents=True, exist_ok=True)
    with (RESULTS / f"{name}.csv").open("w", newline="") as f:
        fields = []
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (RESULTS / f"{name}.env.json").write_text(json.dumps(environment(cfg), indent=2, ensure_ascii=False))
    print(f"  -> results/{name}.csv ({len(rows)} rows)", flush=True)


def reference(text, pattern):
    return [i for i in range(len(text) - len(pattern) + 1) if text.startswith(pattern, i)]


def time_once(fn, text, pattern, collect=True):
    # collect=True: 재기 직전에 쓰레기 정리 (12/5~). 12/7에 보니 작은 함수는 이것만으로 몇 배 느려진다.
    # collect=False: 정리 없이 잰다 (짧은 텍스트 실험에서 비교용)
    if collect:
        gc.collect()
    gc.disable()
    t0 = time.perf_counter_ns()
    out = fn(text, pattern)
    t1 = time.perf_counter_ns()
    gc.enable()
    return t1 - t0, out


def cases(cfg):
    for kind in cfg["kinds"]:
        for n in cfg["ns"]:
            text = inputs.text_for(kind, n)
            for m in cfg["ms"]:
                for pid, pattern in enumerate(inputs.patterns_for(text, m, cfg["patterns"])):
                    yield kind, n, m, pid, text, pattern, reference(text, pattern)


def exp_main(cfg):
    rng = random.Random(1)
    rows = []
    for kind, n, m, pid, text, pattern, want in cases(cfg):
        for rep in range(cfg["reps"]):
            order = list(TIMED)
            rng.shuffle(order)
            for algo in order:
                ns, out = time_once(TIMED[algo], text, pattern)
                if out != want:
                    raise SystemExit(f"WRONG: {algo} {kind} n={n} m={m}")
                rows.append({"kind": kind, "n": n, "m": m, "pattern": pid, "algo": algo,
                             "rep": rep, "ns": ns, "matches": len(want)})
        if pid == cfg["patterns"] - 1 and m == cfg["ms"][-1]:
            print(f"main  {kind:7s} n={n:>9,} done", flush=True)
    save("main", rows, cfg)


def exp_count(cfg):
    rows = []
    for kind, n, m, pid, text, pattern, want in cases(cfg):
        for algo, fn in COUNTED.items():
            out, st = fn(text, pattern)
            if out != want:
                raise SystemExit(f"WRONG: counted {algo} {kind} n={n} m={m}")
            rows.append({"kind": kind, "n": n, "m": m, "pattern": pid, "algo": algo,
                         "matches": len(want), **st})
        if pid == cfg["patterns"] - 1 and m == cfg["ms"][-1]:
            print(f"count {kind:7s} n={n:>9,} done", flush=True)
    save("count", rows, cfg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["main", "count", "all"])
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    cfg = dict(QUICK if args.quick else FULL, quick=args.quick)
    t0 = time.time()
    if args.which in ("count", "all"):
        exp_count(cfg)
    if args.which in ("main", "all"):
        exp_main(cfg)
    print(f"finished in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
