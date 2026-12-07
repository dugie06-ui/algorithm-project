"""12/7 실험 두 가지. 재기 전에 예측부터 한다 (12/6과 같은 방식).

  python3 src/extra.py prep               # 전처리만 따로 잰다 -> results/prep_cold.csv, prep_warm.csv
  python3 src/extra.py short predict      # 짧은 텍스트: 비교 횟수 세고 시간 예측 -> results/short_pred.csv
  python3 src/extra.py short measure      #   실제 시간 -> results/short_cold.csv, short_warm.csv
  python3 src/extra.py short compare      #   예측과 비교, 순위가 뒤집히는 n
  python3 src/extra.py real predict       # 실제 DNA: -> results/real_pred.csv, real_count.csv
  python3 src/extra.py real measure       #   -> results/real.csv
  python3 src/extra.py real control       #   대조군: 같은 때에 무작위 DNA n = 100만도 다시 잰다 -> results/real_control.csv
  python3 src/extra.py real compare       #   예측, 무작위 DNA(12/5, 대조군)와 비교

짧은 텍스트
- 영어·무작위 DNA·이진, n = 100, 300, 1천, 3천, 1만, 3만, m = 4, 16, 64, 256 (m ≤ n), 패턴 5개 × 20회
- 예측: 고친 모형(cost_model_v2.json) 그대로(pred_ns), 여기에 따로 잰 전처리 시간을 더한 것(pred_ns_prep_cold/warm)
  전처리 시간에는 함수를 한 번 부르는 고정 비용도 들어 있다. 단순 비교는 전처리가 없으니 빈 함수로 이 고정 비용만 잰다
- 측정 방법 두 가지 (12/7에 발견): 재기 직전 쓰레기 정리(gc.collect)를 하면(cold) 작은 함수가 몇 배 느려진다.
  12/5와 같은 cold와, 정리 없이 재는 warm을 둘 다 잰다

실제 DNA
- 세균(bacteria), 사람 21번 염색체(human), n = 1천~100만, m = 4~256, 패턴 5개 × 10회 (12/5 본 실험과 같은 조건)
- 예측은 고친 모형 그대로. 같은 n, m의 무작위 DNA(results/main.csv)와도 비교한다
"""

import argparse
import csv
import json
import random
import statistics as st

import bench
import inputs
import search

ORDER = ["brute_force", "kmp", "boyer_moore", "boyer_moore_bc", "rabin_karp"]
SHORT = {"brute_force": "단순", "kmp": "KMP", "boyer_moore": "BM",
         "boyer_moore_bc": "BM(나쁜문자)", "rabin_karp": "RK"}

SHORT_CFG = {"kinds": ["english", "dna", "binary"], "ns": [100, 300, 1_000, 3_000, 10_000, 30_000],
             "ms": [4, 16, 64, 256], "patterns": 5, "reps": 20}
REAL_CFG = {"kinds": ["bacteria", "human"], "ns": [1_000, 10_000, 100_000, 1_000_000],
            "ms": [4, 16, 64, 256], "patterns": 5, "reps": 10}
# 대조군: 12/5 무작위 DNA는 다른 날 잰 것이라, 같은 때에 무작위 DNA를 다시 잰다 (실제 DNA를 잰 직후)
CONTROL_CFG = {"kinds": ["dna", "bacteria", "human"], "ns": [1_000_000], "ms": [4, 16, 64, 256],
               "patterns": 5, "reps": 5}
PREP_CFG = {"kinds": ["english", "dna", "binary"], "n": 30_000, "ms": [4, 16, 64, 256],
            "patterns": 5, "reps": 50}


def rk_prep(text, pattern, base=search.RK_BASE, mod=search.RK_MOD):
    # search.rabin_karp의 검색 전 준비 부분과 같은 코드
    m = len(pattern)
    high = pow(base, m - 1, mod)
    hp = hw = 0
    for k in range(m):
        hp = (hp * base + ord(pattern[k])) % mod
        hw = (hw * base + ord(text[k])) % mod
    return high, hp, hw


MODES = {"cold": True, "warm": False}  # 재기 직전 gc.collect를 하나

PREP = {
    "brute_force": lambda t, p: None,  # 전처리 없음. 함수를 부르는 고정 비용만
    "kmp": lambda t, p: search.kmp_failure(p),
    "boyer_moore": lambda t, p: (search.bm_bad_char(p), search.bm_good_suffix(p)),
    "boyer_moore_bc": lambda t, p: search.bm_bad_char(p),
    "rabin_karp": rk_prep,
}


def load_model():
    return json.loads((bench.RESULTS / "cost_model_v2.json").read_text())["model"]


def read_csv(name):
    with open(bench.RESULTS / name, newline="") as f:
        return list(csv.DictReader(f))


def medians(rows, keys):
    # 패턴마다 반복의 중앙값 -> 패턴들의 중앙값
    per = {}
    for r in rows:
        per.setdefault(tuple(r[k] for k in keys) + (r["pattern"],), []).append(int(r["ns"]))
    out = {}
    for k, v in per.items():
        out.setdefault(k[:-1], []).append(st.median(v))
    return {k: st.median(v) for k, v in out.items()}


def cases(cfg):
    for kind in cfg["kinds"]:
        for n in cfg["ns"]:
            text = inputs.text_for(kind, n)
            for m in cfg["ms"]:
                if m > n:
                    continue
                yield kind, n, m, text, inputs.patterns_for(text, m, cfg["patterns"])


# ---------- 전처리 시간 ----------

def prep():
    for mode, collect in MODES.items():
        rng = random.Random(7)
        rows = []
        for kind in PREP_CFG["kinds"]:
            text = inputs.text_for(kind, PREP_CFG["n"])
            for m in PREP_CFG["ms"]:
                for pi, p in enumerate(inputs.patterns_for(text, m, PREP_CFG["patterns"])):
                    for rep in range(PREP_CFG["reps"]):
                        order = list(ORDER)
                        rng.shuffle(order)
                        for algo in order:
                            ns, _ = bench.time_once(PREP[algo], text, p, collect)
                            rows.append({"kind": kind, "m": m, "algo": algo, "pattern": pi, "rep": rep, "ns": ns})
        bench.save(f"prep_{mode}", rows, {**PREP_CFG, "mode": mode})
        t = prep_table(mode)
        print(f"[{mode}] 전처리 시간 (μs, 단순 비교 = 함수 부르는 고정 비용)")
        for kind in PREP_CFG["kinds"]:
            print(f"  {kind:7s}", "  ".join(f"m={m}: " + " ".join(f"{SHORT[a]} {t[(kind, m, a)] / 1e3:.2f}" for a in ORDER)
                                           for m in PREP_CFG["ms"]))


def prep_table(mode):
    t = medians(read_csv(f"prep_{mode}.csv"), ["kind", "m", "algo"])
    return {(k, int(m), a): v for (k, m, a), v in t.items()}


# ---------- 예측 ----------

def predict(which):
    cfg = SHORT_CFG if which == "short" else REAL_CFG
    model = load_model()
    prep_t = {mode: prep_table(mode) for mode in MODES} if which == "short" else {}
    rows, counts = [], []
    for kind, n, m, text, pats in cases(cfg):
        for pi, p in enumerate(pats):
            want = bench.reference(text, p)
            for algo in ORDER:
                out, c = bench.COUNTED[algo](text, p)
                if out != want:
                    raise SystemExit(f"WRONG: counted {algo} {kind} n={n} m={m}")
                counts.append({"kind": kind, "n": n, "m": m, "algo": algo, "pattern": pi,
                               "cmp": c["cmp"], "pre": c["pre"], "windows": c["windows"]})
        for algo in ORDER:
            cs = [c for c in counts[-len(pats) * len(ORDER):] if c["algo"] == algo]
            w = st.median(c["windows"] for c in cs)
            k = st.median(c["cmp"] for c in cs)
            pred = model[algo]["ns_per_window"] * w + model[algo]["ns_per_cmp"] * k
            row = {"kind": kind, "n": n, "m": m, "algo": algo, "windows": w, "cmp": k, "pred_ns": round(pred)}
            if which == "short":
                for mode in MODES:
                    row[f"pred_ns_prep_{mode}"] = round(pred + prep_t[mode][(kind, m, algo)])
            rows.append(row)
    bench.save(f"{which}_pred", rows, {**cfg, "model": "results/cost_model_v2.json",
                                       **({"prep": "results/prep_cold.csv, prep_warm.csv"} if which == "short" else {})})
    if which == "real":
        bench.save("real_count", counts, cfg)


# ---------- 측정 ----------

def measure(which):
    cfg = {"short": SHORT_CFG, "real": REAL_CFG, "control": CONTROL_CFG}[which]
    modes = MODES if which == "short" else {"cold": True}  # 실제 DNA는 12/5와 같은 방법(cold)만
    for mode, collect in modes.items():
        rng = random.Random(77)
        rows = []
        for kind, n, m, text, pats in cases(cfg):
            for pi, p in enumerate(pats):
                want = bench.reference(text, p)
                for rep in range(cfg["reps"]):
                    order = list(ORDER)
                    rng.shuffle(order)
                    for algo in order:
                        ns, out = bench.time_once(bench.TIMED[algo], text, p, collect)
                        if out != want:
                            raise SystemExit(f"WRONG: {algo} {kind} n={n} m={m}")
                        rows.append({"kind": kind, "n": n, "m": m, "algo": algo, "pattern": pi, "rep": rep, "ns": ns})
            print(f"{which} [{mode}] {kind} n={n:>9,} m={m:<3d} done", flush=True)
        name = {"short": f"short_{mode}", "real": "real", "control": "real_control"}[which]
        bench.save(name, rows, {**cfg, "mode": mode})


# ---------- 비교 ----------

def crossover(times, kind, ms, ns, algo):
    # algo가 단순 비교보다 빨라지고 그 뒤로 계속 빠른 가장 작은 n (없으면 None)
    out = {}
    for m in ms:
        grid = [n for n in ns if (kind, n, m, algo) in times]
        win = [times[(kind, n, m, algo)] < times[(kind, n, m, "brute_force")] for n in grid]
        first = None
        for i in range(len(grid)):
            if all(win[i:]):
                first = grid[i]
                break
        out[m] = first
    return out


def compare(which):
    cfg = SHORT_CFG if which == "short" else REAL_CFG
    pred = {(r["kind"], int(r["n"]), int(r["m"]), r["algo"]): r for r in read_csv(f"{which}_pred.csv")}
    if which == "short":
        for mode in MODES:
            real = {(k, int(n), int(m), a): v for (k, n, m, a), v in
                    medians(read_csv(f"short_{mode}.csv"), ["kind", "n", "m", "algo"]).items()}
            print(f"\n######## 측정: {mode} ########")
            compare_block(cfg, pred, real, ["pred_ns", f"pred_ns_prep_{mode}"], crossing=True)
        return
    real = {(k, int(n), int(m), a): v for (k, n, m, a), v in medians(read_csv(f"{which}.csv"), ["kind", "n", "m", "algo"]).items()}
    compare_block(cfg, pred, real, ["pred_ns"], crossing=False)
    compare_real(cfg, real)


def compare_block(cfg, pred, real, cols, crossing):
    for col in cols:
        print(f"\n== 예측: {col} ==")
        for kind in cfg["kinds"]:
            errs_by_n = {}
            for (k, n, m, a), r in pred.items():
                if k == kind:
                    errs_by_n.setdefault(n, []).append((int(r[col]) - real[(k, n, m, a)]) / real[(k, n, m, a)])
            print(f"  {kind:8s} 오차 중앙값(절댓값) " + "  ".join(
                f"n={n:,}: {st.median([abs(e) for e in v]) * 100:.0f}%" for n, v in sorted(errs_by_n.items())))
        if crossing:
            for kind in cfg["kinds"]:
                for algo in ("boyer_moore", "kmp"):
                    pt = {k: int(r[col]) for k, r in pred.items()}
                    print(f"  {kind:8s} {SHORT[algo]}가 단순 비교보다 빨라지는 n  예측 {crossover(pt, kind, cfg['ms'], cfg['ns'], algo)}"
                          f"  실제 {crossover(real, kind, cfg['ms'], cfg['ns'], algo)}")


def compare_real(cfg, real):
    rnd = {(k, int(n), int(m), a): v for (k, n, m, a), v in medians(read_csv("main.csv"), ["kind", "n", "m", "algo"]).items()}
    cnt = {}
    for r in read_csv("real_count.csv"):
        cnt.setdefault((r["kind"], int(r["n"]), int(r["m"]), r["algo"]), []).append(int(r["cmp"]))
    rcnt = {}
    for r in read_csv("count.csv"):
        if r["kind"] == "dna":
            rcnt.setdefault((int(r["n"]), int(r["m"]), r["algo"]), []).append(int(r["cmp"]))
    n = 1_000_000
    print(f"\n== n = {n:,}: 시간 ms (실제 DNA / 무작위 DNA) ==")
    for kind in cfg["kinds"]:
        print(f"  {kind}")
        for m in cfg["ms"]:
            print(f"    m={m:<4d}" + "  ".join(
                f"{SHORT[a]} {real[(kind, n, m, a)] / 1e6:6.1f}/{rnd[('dna', n, m, a)] / 1e6:6.1f}" for a in ORDER))
    print(f"\n== n = {n:,}: 글자당 비교 횟수 (실제 / 무작위) ==")
    for kind in cfg["kinds"]:
        print(f"  {kind}")
        for m in cfg["ms"]:
            print(f"    m={m:<4d}" + "  ".join(
                f"{SHORT[a]} {st.median(cnt[(kind, n, m, a)]) / n:.3f}/{st.median(rcnt[(n, m, a)]) / n:.3f}"
                for a in ORDER if a != "rabin_karp"))
    for kind in cfg["kinds"]:
        same = sum(sorted(ORDER, key=lambda a: real[(kind, nn, m, a)]) == sorted(ORDER, key=lambda a: rnd[("dna", nn, m, a)])
                   for nn in cfg["ns"] for m in cfg["ms"])
        print(f"  {kind}: 무작위 DNA(12/5)와 순위가 완전히 같은 조건 {same}/16")
    try:
        ctl = {(k, int(nn), int(m), a): v for (k, nn, m, a), v in
               medians(read_csv("real_control.csv"), ["kind", "n", "m", "algo"]).items()}
    except FileNotFoundError:
        return
    print(f"\n== 대조군 (같은 때에 잼), n = {n:,}: 실제 ÷ 무작위 시간 ==")
    for kind in cfg["kinds"]:
        print(f"  {kind}")
        for m in cfg["ms"]:
            print(f"    m={m:<4d}" + "  ".join(f"{SHORT[a]} {ctl[(kind, n, m, a)] / ctl[('dna', n, m, a)]:.2f}" for a in ORDER))
        same = sum(sorted(ORDER, key=lambda a: ctl[(kind, n, m, a)]) == sorted(ORDER, key=lambda a: ctl[("dna", n, m, a)])
                   for m in cfg["ms"])
        print(f"    순위가 같은 m: {same}/4")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("which", choices=["prep", "short", "real"])
    ap.add_argument("step", nargs="?", choices=["predict", "measure", "compare", "control"])
    args = ap.parse_args()
    if args.which == "prep":
        prep()
    else:
        if args.step == "control":
            measure("control")
        else:
            {"predict": predict, "measure": measure, "compare": compare}[args.step](args.which)


if __name__ == "__main__":
    main()
