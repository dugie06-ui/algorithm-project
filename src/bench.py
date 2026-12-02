"""실험 돌리는 코드. 결과는 results/<실험>.csv, 환경은 results/<실험>.env.json

  python3 src/bench.py all          # 전체
  python3 src/bench.py all --quick  # 작게 (1분 안)
  python3 src/bench.py main         # 하나만

실험: main(시간) count(비교 횟수) worst(최악 입력) hash(RK 모듈러)
      memory(tracemalloc) small(작은 n) trace(그림 1)
- perf_counter_ns로 함수 호출 전체(전처리 포함) 측정, 재는 동안 gc 끔, 순서 섞음
- 매번 str.find 결과랑 비교해서 틀리면 멈춤
"""

import argparse
import csv
import gc
import json
import platform
import random
import statistics
import subprocess
import sys
import time
import tracemalloc
from datetime import datetime, timezone
from pathlib import Path

import counted
import inputs
import search

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

FULL = {
    "kinds": ["english", "dna", "binary"],
    "ns": [1_000, 10_000, 100_000, 1_000_000],
    "ms": [4, 16, 64, 256],
    "patterns": 5,
    "reps": 10,
    "worst_ns": [1_000, 10_000, 100_000],
    "worst_reps": 5,
    "hash_mods": [3, 7, 31, 101, 1_009, 10_007, 100_003, 1_000_003, 1_000_000_007],
    "hash_n": 1_000_000,
    "hash_reps": 5,
    "small_ns": [100, 300, 1_000, 3_000, 10_000],
    "small_ms": [4, 16, 64],
    "small_reps": 30,
}

QUICK = {
    **FULL,
    "ns": [1_000, 10_000, 100_000],
    "patterns": 2,
    "reps": 3,
    "worst_ns": [1_000, 10_000],
    "worst_reps": 2,
    "hash_n": 100_000,
    "hash_reps": 2,
    "small_reps": 5,
}

TIMED = {**search.ALGORITHMS, "builtin_find": search.builtin_find}


# ---------------------------------------------------------------------------
# 공통 도구
# ---------------------------------------------------------------------------
def environment(settings):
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
    return {
        "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0],
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "cpu": cpu,
        "git_commit": commit or "(not a git checkout)",
        "settings": settings,
    }


def save(name, rows, settings):
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        fields = list(rows[0].keys())
        for r in rows:
            for k in r:
                if k not in fields:
                    fields.append(k)
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (RESULTS / f"{name}.env.json").write_text(
        json.dumps(environment(settings), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  -> {path.relative_to(ROOT)} ({len(rows)} rows)")


def timed_call(fn, text, pattern, number=1):
    # number번 불러서 1회당 ns
    gc.collect()
    gc.disable()
    try:
        t0 = time.perf_counter_ns()
        for _ in range(number):
            out = fn(text, pattern)
        t1 = time.perf_counter_ns()
    finally:
        gc.enable()
    return (t1 - t0) / number, out


def check(out, want, where):
    if out != want:
        raise SystemExit(f"WRONG ANSWER: {where}: got {len(out)} matches, want {len(want)}")


def progress(msg):
    print(msg, flush=True)


# ---------------------------------------------------------------------------
# 실험
# ---------------------------------------------------------------------------
def exp_main(cfg):
    rows = []
    rng = random.Random(1)
    for kind in cfg["kinds"]:
        for n in cfg["ns"]:
            text = inputs.text_for(kind, n)
            for m in cfg["ms"]:
                if m > n:
                    continue
                pats = inputs.patterns_for(text, m, cfg["patterns"])
                for pid, pattern in enumerate(pats):
                    want = search.builtin_find(text, pattern)
                    for rep in range(cfg["reps"]):
                        order = list(TIMED)
                        rng.shuffle(order)
                        for algo in order:
                            ns, out = timed_call(TIMED[algo], text, pattern)
                            check(out, want, f"main {kind} n={n} m={m} {algo}")
                            rows.append({"kind": kind, "n": n, "m": m, "pattern": pid,
                                         "algo": algo, "rep": rep, "ns": round(ns),
                                         "matches": len(want)})
            progress(f"main  {kind:7s} n={n:>9,} done")
    save("main", rows, cfg)


def stat_row(st):
    keys = ["cmp", "pre", "windows", "table", "max_per_char", "hash_updates", "hash_hits", "spurious"]
    return {k: st.get(k, "") for k in keys}


def exp_count(cfg):
    rows = []
    for kind in cfg["kinds"]:
        for n in cfg["ns"]:
            text = inputs.text_for(kind, n)
            for m in cfg["ms"]:
                if m > n:
                    continue
                for pid, pattern in enumerate(inputs.patterns_for(text, m, cfg["patterns"])):
                    want = search.builtin_find(text, pattern)
                    for algo, fn in counted.ALGORITHMS.items():
                        out, st = fn(text, pattern)
                        check(out, want, f"count {kind} n={n} m={m} {algo}")
                        rows.append({"kind": kind, "n": n, "m": m, "pattern": pid, "algo": algo,
                                     "matches": len(want), **stat_row(st)})
            progress(f"count {kind:7s} n={n:>9,} done")
    save("count", rows, cfg)


def exp_worst(cfg):
    count_rows, time_rows = [], []
    algos_t = {**search.ALGORITHMS, "boyer_moore_galil": search.boyer_moore_galil}
    algos_c = {**counted.ALGORITHMS, **counted.EXTRA}
    rng = random.Random(2)
    for case in ["w1", "w2", "w3"]:
        for n in cfg["worst_ns"]:
            for m in cfg["ms"]:
                if m > n:
                    continue
                text, pattern = inputs.worst_case(case, n, m)
                want = search.builtin_find(text, pattern)
                for algo, fn in algos_c.items():
                    out, st = fn(text, pattern)
                    check(out, want, f"worst {case} {algo}")
                    count_rows.append({"case": case, "n": n, "m": m, "algo": algo,
                                       "matches": len(want), **stat_row(st)})
                for rep in range(cfg["worst_reps"]):
                    order = list(algos_t)
                    rng.shuffle(order)
                    for algo in order:
                        ns, out = timed_call(algos_t[algo], text, pattern)
                        check(out, want, f"worst {case} {algo}")
                        time_rows.append({"case": case, "n": n, "m": m, "algo": algo,
                                          "rep": rep, "ns": round(ns)})
            progress(f"worst {case} n={n:>9,} done")
    save("worst_count", count_rows, cfg)
    save("worst_time", time_rows, cfg)


def exp_hash(cfg):
    rows = []
    for kind in ["english", "dna"]:
        n = cfg["hash_n"]
        text = inputs.text_for(kind, n)
        m = 16
        for pid, pattern in enumerate(inputs.patterns_for(text, m, 3)):
            want = search.builtin_find(text, pattern)
            for mod in cfg["hash_mods"]:
                out, st = counted.rabin_karp(text, pattern, mod=mod)
                check(out, want, f"hash {kind} q={mod}")

                def fn(t, p, mod=mod):
                    return search.rabin_karp(t, p, mod=mod)
                times = []
                for _ in range(cfg["hash_reps"]):
                    ns, out = timed_call(fn, text, pattern)
                    check(out, want, f"hash {kind} q={mod}")
                    times.append(ns)
                rows.append({"kind": kind, "n": n, "m": m, "pattern": pid, "mod": mod,
                             "matches": len(want), "ns_median": round(statistics.median(times)),
                             **stat_row(st)})
        progress(f"hash  {kind} done")
    save("hash", rows, cfg)


def exp_memory(cfg):
    rows = []
    n = max(cfg["ns"])
    cases = []
    for kind in ["english", "binary"]:
        text = inputs.text_for(kind, n)
        for m in [4, 256]:
            cases.append((kind, text, inputs.patterns_for(text, m, 1)[0]))
    text, pattern = inputs.worst_case("w2", max(cfg["worst_ns"]), 16)
    cases.append(("w2", text, pattern))
    for kind, text, pattern in cases:
        want = search.builtin_find(text, pattern)
        for algo, fn in TIMED.items():
            gc.collect()
            tracemalloc.start()
            out = fn(text, pattern)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            check(out, want, f"memory {kind} {algo}")
            # 결과 리스트만의 크기도 따로 잼
            tracemalloc.start()
            copy = [int(str(x)) for x in want]
            out_only = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            del copy
            rows.append({"kind": kind, "n": len(text), "m": len(pattern), "algo": algo,
                         "matches": len(want), "peak_bytes": peak,
                         "output_bytes": out_only})
    progress("memory done")
    save("memory", rows, cfg)


def exp_small(cfg):
    rows = []
    rng = random.Random(3)
    for n in cfg["small_ns"]:
        text = inputs.text_for("english", n)
        for m in cfg["small_ms"]:
            if m > n:
                continue
            number = max(1, 20_000 // n)
            for pid, pattern in enumerate(inputs.patterns_for(text, m, 5)):
                want = search.builtin_find(text, pattern)
                for rep in range(cfg["small_reps"]):
                    order = list(search.ALGORITHMS)
                    rng.shuffle(order)
                    for algo in order:
                        ns, out = timed_call(search.ALGORITHMS[algo], text, pattern, number)
                        check(out, want, f"small {algo}")
                        rows.append({"what": "search", "n": n, "m": m, "pattern": pid,
                                     "algo": algo, "rep": rep, "ns": round(ns)})
        progress(f"small n={n} done")
    # 전처리만 따로
    pre = {
        "kmp": lambda p: search.kmp_failure(p),
        "boyer_moore": lambda p: (search.bm_bad_char(p), search.bm_good_suffix(p)),
        "rabin_karp": lambda p: search.rabin_karp(p, p),
    }
    text = inputs.text_for("english", 100_000)
    for m in [4, 16, 64, 256]:
        pattern = inputs.patterns_for(text, m, 1)[0]
        for algo, fn in pre.items():
            for rep in range(cfg["small_reps"]):
                ns, _ = timed_call(lambda t, p, fn=fn: fn(p), None, pattern, 200)
                rows.append({"what": "preprocess", "n": 0, "m": m, "pattern": 0,
                             "algo": algo, "rep": rep, "ns": round(ns)})
    save("small", rows, cfg)


TRACE_SENTENCE_START = "Call me Ishmael."
TRACE_PATTERN = "money in"


def exp_trace(cfg):
    full = inputs.english_text()
    start = full.index(TRACE_SENTENCE_START)
    text = full[start:start + 120]
    pattern = TRACE_PATTERN
    rows = []
    for algo, fn in counted.ALGORITHMS.items():
        trace = [0] * len(text)
        out, st = fn(text, pattern, trace=trace)
        for pos, c in enumerate(text):
            rows.append({"algo": algo, "pos": pos, "char": c, "count": trace[pos],
                         "match_at": out[0] if out else -1, "total": st["cmp"]})
    save("trace", rows, {"text_start": start, "length": len(text), "pattern": pattern})


EXPERIMENTS = {
    "main": exp_main,
    "count": exp_count,
    "worst": exp_worst,
    "hash": exp_hash,
    "memory": exp_memory,
    "small": exp_small,
    "trace": exp_trace,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("which", choices=["all", *EXPERIMENTS])
    ap.add_argument("--quick", action="store_true", help="작게 줄인 설정")
    args = ap.parse_args()
    cfg = dict(QUICK if args.quick else FULL)
    cfg["quick"] = args.quick
    names = list(EXPERIMENTS) if args.which == "all" else [args.which]
    t0 = time.time()
    for name in names:
        progress(f"[{name}]")
        EXPERIMENTS[name](cfg)
    progress(f"finished in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
