"""재현 확인 (12/10). 원래 결과(results/)와 다른 컴퓨터에서 다시 돌린 결과(results/codespaces/)를 비교한다.

  make reproduce            # 전체를 results/codespaces/에 다시 돌리고 이 비교까지 (약 20분)
  python3 src/reproduce.py  # 비교만

- 비교 횟수는 컴퓨터와 상관없이 같아야 한다 -> 그대로 같은지 본다
- 시간은 컴퓨터마다 다르다 -> 순위와 결론이 같은지, 시간이 몇 배인지 본다
- 결과는 화면에 출력하고 results/codespaces/reproduce_summary.json에도 남긴다
"""

import csv
import json
import os
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "results"
NEW = ROOT / os.environ.get("REPRO_DIR", "results/codespaces")

ORDER = ["brute_force", "kmp", "boyer_moore", "boyer_moore_bc", "rabin_karp"]
SHORT = {"brute_force": "단순", "kmp": "KMP", "boyer_moore": "BM",
         "boyer_moore_bc": "BM(나쁜문자)", "rabin_karp": "RK"}
KINDS = ["english", "dna", "binary"]
MS = [4, 16, 64, 256]


def rows(d, name):
    with open(d / name, newline="") as f:
        return list(csv.DictReader(f))


def medians(rs, keys, has_pattern=True):
    per = {}
    for r in rs:
        k = tuple(r[x] for x in keys) + ((r["pattern"],) if has_pattern else ())
        per.setdefault(k, []).append(int(r["ns"]))
    out = {}
    for k, v in per.items():
        out.setdefault(k[:len(keys)], []).append(st.median(v))
    return {k: st.median(v) for k, v in out.items()}


def env(d):
    try:
        e = json.loads((d / "main.env.json").read_text())
    except FileNotFoundError:
        return {}
    return {k: e.get(k) for k in ("platform", "cpu", "python", "started")}


def same_counts(name, cols):
    a = rows(OLD, name)
    b = rows(NEW, name)
    key = lambda r: tuple(r[c] for c in cols)  # noqa: E731
    return sorted(map(key, a)) == sorted(map(key, b)), len(a)


def crossover(t, kind, ns, m, algo="boyer_moore"):
    grid = [n for n in ns if (kind, str(n), str(m), algo) in t]
    win = [t[(kind, str(n), str(m), algo)] < t[(kind, str(n), str(m), "brute_force")] for n in grid]
    for i in range(len(grid)):
        if all(win[i:]):
            return grid[i]
    return None


def main():
    if not (NEW / "main.csv").exists():
        sys.exit(f"{NEW.relative_to(ROOT)}/main.csv가 없다. 먼저 make reproduce를 실행할 것")
    out = {"old_env": env(OLD), "new_env": env(NEW)}
    print("== 실행 환경 ==")
    for tag in ("old_env", "new_env"):
        e = out[tag]
        print(f"  {'원래' if tag == 'old_env' else '다시'}: {e.get('cpu')} | {e.get('platform')} | Python {e.get('python')}")

    print("\n== 1. 비교 횟수 (컴퓨터와 상관없이 같아야 함) ==")
    checks = [("count.csv", ["kind", "n", "m", "pattern", "algo", "cmp", "pre", "windows"]),
              ("real_count.csv", ["kind", "n", "m", "algo", "pattern", "cmp", "pre", "windows"]),
              ("worst_pred.csv", ["kind", "n", "m", "algo", "cmp", "windows"])]
    out["counts_same"] = {}
    for name, cols in checks:
        ok, nrows = same_counts(name, cols)
        out["counts_same"][name] = ok
        print(f"  {name}: {'같음' if ok else '다름!'} ({nrows}줄)")

    print("\n== 2. 본 실험 n = 100만: 순위와 시간 ==")
    old = medians(rows(OLD, "main.csv"), ["kind", "n", "m", "algo"])
    new = medians(rows(NEW, "main.csv"), ["kind", "n", "m", "algo"])
    same_rank = 0
    for k in KINDS:
        for m in MS:
            ro = sorted(ORDER, key=lambda a: old[(k, "1000000", str(m), a)])
            rn = sorted(ORDER, key=lambda a: new[(k, "1000000", str(m), a)])
            same_rank += ro == rn
            if ro != rn:
                print(f"  순위 다름 {k} m={m}: 원래 {' < '.join(SHORT[a] for a in ro)} / 다시 {' < '.join(SHORT[a] for a in rn)}")
    out["main_same_rank"] = same_rank
    print(f"  순위가 완전히 같은 조건: {same_rank}/12")
    ratio = {a: [new[(k, '1000000', str(m), a)] / old[(k, '1000000', str(m), a)] for k in KINDS for m in MS] for a in ORDER}
    out["time_ratio_new_over_old"] = {a: [round(min(v), 2), round(st.median(v), 2), round(max(v), 2)] for a, v in ratio.items()}
    print("  다시 ÷ 원래 시간 (최소 / 중앙 / 최대): " + "  ".join(
        f"{SHORT[a]} {min(v):.2f}/{st.median(v):.2f}/{max(v):.2f}" for a, v in ratio.items()))

    def rng(t, k, a, b, ms=MS):
        v = [t[(k, "1000000", str(m), a)] / t[(k, "1000000", str(m), b)] for m in ms]
        return [round(min(v), 2), round(max(v), 2)]

    print("\n== 3. 주요 결론 (원래 → 다시) ==")
    concl = {
        "영어 KMP ÷ 단순": (rng(old, "english", "kmp", "brute_force"), rng(new, "english", "kmp", "brute_force")),
        "DNA KMP ÷ 단순": (rng(old, "dna", "kmp", "brute_force"), rng(new, "dna", "kmp", "brute_force")),
        "이진 KMP ÷ 단순": (rng(old, "binary", "kmp", "brute_force"), rng(new, "binary", "kmp", "brute_force")),
        "이진 BM(나쁜문자) ÷ 단순": (rng(old, "binary", "boyer_moore_bc", "brute_force"),
                               rng(new, "binary", "boyer_moore_bc", "brute_force")),
        "이진 BM ÷ BM(나쁜문자), m=256": (rng(old, "binary", "boyer_moore", "boyer_moore_bc", [256]),
                                     rng(new, "binary", "boyer_moore", "boyer_moore_bc", [256])),
        "영어 RK ÷ 단순": (rng(old, "english", "rabin_karp", "brute_force"), rng(new, "english", "rabin_karp", "brute_force")),
    }
    mo = json.loads((OLD / "cost_model.json").read_text())
    mn = json.loads((NEW / "cost_model.json").read_text())
    concl["상관계수(비교 횟수, 시간)"] = (mo["corr_time_cmp_all"], mn["corr_time_cmp_all"])
    v2o = json.loads((OLD / "cost_model_v2.json").read_text())
    v2n = json.loads((NEW / "cost_model_v2.json").read_text())
    concl["공통 비교당 비용 b (ns)"] = (v2o["b_common_ns"], v2n["b_common_ns"])
    for a in ORDER:
        concl[f"위치당 비용 a, {SHORT[a]} (ns)"] = (v2o["model"][a]["ns_per_window"], v2n["model"][a]["ns_per_window"])
    out["conclusions"] = concl
    for k, (a, b) in concl.items():
        print(f"  {k}: {a} → {b}")

    print("\n== 4. 최악 입력 (n = 10만) ==")
    w = {}
    for d, tag in ((OLD, "old"), (NEW, "new")):
        t = medians(rows(d, "worst.csv"), ["kind", "n", "m", "algo"], has_pattern=False)
        first = sum(min(ORDER, key=lambda a: t[(k, "100000", str(m), a)]) == "kmp" for k in ("w1", "w3") for m in MS)
        four = [t[("w3", "100000", "256", a)] for a in ORDER if a != "kmp"]
        w[tag] = {"kmp_first": first, "w3_m256_four_max_over_min": round(max(four) / min(four), 2)}
    out["worst"] = w
    print(f"  KMP 1등인 조건 (8개 중): {w['old']['kmp_first']} → {w['new']['kmp_first']}")
    print(f"  w3 m=256 KMP 뺀 넷의 최대 ÷ 최소: {w['old']['w3_m256_four_max_over_min']} → {w['new']['w3_m256_four_max_over_min']}")

    print("\n== 5. 짧은 텍스트: BM이 단순 비교보다 빨라지는 n ==")
    ns = [100, 300, 1000, 3000, 10000, 30000]
    sh = {}
    for mode in ("cold", "warm"):
        to = medians(rows(OLD, f"short_{mode}.csv"), ["kind", "n", "m", "algo"])
        tn = medians(rows(NEW, f"short_{mode}.csv"), ["kind", "n", "m", "algo"])
        same = 0
        for k in KINDS:
            line = []
            for m in MS:
                a, b = crossover(to, k, ns, m), crossover(tn, k, ns, m)
                same += a == b
                line.append(f"m={m}: {a}→{b}")
            print(f"  [{mode}] {k:7s} " + "  ".join(line))
        sh[mode] = same
        print(f"  [{mode}] 같은 칸: {same}/12")
    out["short_same_crossover"] = sh

    print("\n== 6. 예측 오차 (각자 자기 컴퓨터에서 만든 모형으로 예측) ==")
    pe = {}
    for d, tag in ((OLD, "old"), (NEW, "new")):
        t = medians(rows(d, "real.csv"), ["kind", "n", "m", "algo"])
        e = [abs(int(r["pred_ns"]) - t[(r["kind"], r["n"], r["m"], r["algo"])]) / t[(r["kind"], r["n"], r["m"], r["algo"])]
             for r in rows(d, "real_pred.csv")]
        tc = medians(rows(d, "short_cold.csv"), ["kind", "n", "m", "algo"])
        ec = [abs(int(r["pred_ns_prep_cold"]) - tc[(r["kind"], r["n"], r["m"], r["algo"])]) / tc[(r["kind"], r["n"], r["m"], r["algo"])]
              for r in rows(d, "short_pred.csv")]
        pe[tag] = {"real_dna_median_err": round(st.median(e), 3), "short_cold_prep_median_err": round(st.median(ec), 3)}
    out["prediction_error"] = pe
    print(f"  실제 DNA 오차 중앙값: {pe['old']['real_dna_median_err']:.1%} → {pe['new']['real_dna_median_err']:.1%}")
    print(f"  짧은 텍스트(cold, 전처리 포함) 오차 중앙값: {pe['old']['short_cold_prep_median_err']:.1%} → {pe['new']['short_cold_prep_median_err']:.1%}")

    (NEW / "reproduce_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"\n-> {(NEW / 'reproduce_summary.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
