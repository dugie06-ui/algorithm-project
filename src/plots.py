"""results/*.csv -> figures/*.png, figures/RESULTS.md  (make figures, matplotlib 필요)
그래프 글자는 영어 (컨테이너에 한글 폰트가 없어서)
"""

import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

# 방식별 색 고정
STYLE = {
    "brute_force":       dict(color="#191919", marker="o", ls="-",  label="Brute force"),
    "kmp":               dict(color="#f47230", marker="s", ls="-",  label="KMP"),
    "boyer_moore":       dict(color="#257de0", marker="^", ls="-",  label="Boyer-Moore"),
    "rabin_karp":        dict(color="#00b894", marker="D", ls="-",  label="Rabin-Karp"),
    "boyer_moore_galil": dict(color="#257de0", marker="^", ls="--", label="Boyer-Moore + Galil", mfc="white"),
    "builtin_find":      dict(color="#9c9c9c", marker="x", ls="--", label="str.find (C, reference)"),
}
FOUR = ["brute_force", "kmp", "boyer_moore", "rabin_karp"]
KIND_TITLE = {"english": "English (Moby Dick)", "dna": "DNA (σ = 4)", "binary": "Binary (σ = 2)"}
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
REF = "#9c9c9c"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": TEXT,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.frameon": False,
    "figure.dpi": 100,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def read(name):
    path = RESULTS / f"{name}.csv"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def med(xs):
    return statistics.median(xs)


def plot_line(ax, xs, ys, algo, **kw):
    st = STYLE[algo]
    ax.plot(xs, ys, color=st["color"], marker=st["marker"], ls=st["ls"], lw=2, ms=5,
            mfc=st.get("mfc", st["color"]), label=st["label"], **kw)


def style_axes(ax, logx=True, logy=True):
    if logx:
        ax.set_xscale("log")
    if logy:
        ax.set_yscale("log")
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / name)
    plt.close(fig)
    print(f"  -> figures/{name}")


def slope(xs, ys):
    lx = [math.log10(x) for x in xs]
    ly = [math.log10(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


# ---------------------------------------------------------------------------
# 요약 값 계산
# ---------------------------------------------------------------------------
def main_times(rows):
    # 패턴마다 반복 중앙값 -> 패턴들 중앙값 (ms)
    per = defaultdict(list)
    for r in rows:
        per[(r["kind"], int(r["n"]), int(r["m"]), r["algo"], r["pattern"])].append(int(r["ns"]))
    by = defaultdict(list)
    for (kind, n, m, algo, _), v in per.items():
        by[(kind, n, m, algo)].append(med(v))
    return {k: med(v) / 1e6 for k, v in by.items()}


def count_ratio(rows, key="cmp"):
    # 비교 횟수 / n, 패턴 평균
    by = defaultdict(list)
    for r in rows:
        by[(r["kind"], int(r["n"]), int(r["m"]), r["algo"])].append(int(r[key]) / int(r["n"]))
    return {k: sum(v) / len(v) for k, v in by.items()}


# ---------------------------------------------------------------------------
# 그림
# ---------------------------------------------------------------------------
def fig_trace(rows):
    # 그림 1: 짧은 문장에서 위치별 비교 횟수
    length = 100
    algos = FOUR
    text = "".join(r["char"] for r in rows if r["algo"] == algos[0])[:length]
    grid = {a: [0] * length for a in algos}
    total = {}
    match_at = None
    for r in rows:
        p = int(r["pos"])
        if p < length:
            grid[r["algo"]][p] = int(r["count"])
        total[r["algo"]] = int(r["total"])
        match_at = int(r["match_at"])
    vmax = max(max(v) for v in grid.values())
    cmap = LinearSegmentedColormap.from_list("blue", ["#ffffff", "#9dc8f7", "#257de0", "#0e3d7e"])
    m = 8
    fig, ax = plt.subplots(figsize=(10, 2.9))
    for row, a in enumerate(algos):
        for p, c in enumerate(grid[a]):
            if c:
                ax.add_patch(plt.Rectangle((p, row), 1, 0.86, color=cmap(c / vmax), lw=0))
                if c > 1:
                    ax.text(p + 0.5, row + 0.43, str(c), ha="center", va="center", fontsize=5.5,
                            color="white" if c / vmax > 0.5 else TEXT)
        ax.text(-1, row + 0.43, STYLE[a]["label"], ha="right", va="center", fontsize=9, color=TEXT)
        ax.text(length + 1, row + 0.43, f"{total[a]} comparisons", ha="left", va="center",
                fontsize=8.5, color=MUTED)
    for p, ch in enumerate(text):
        shown = "⏎" if ch == "\n" else ch
        ax.text(p + 0.5, -0.45, shown, ha="center", va="center", fontsize=6.3,
                family="DejaVu Sans Mono", color=TEXT)
    ax.add_patch(plt.Rectangle((match_at, -0.85), m, len(algos) + 0.75, fill=False,
                               ec="#f47230", lw=1.4))
    ax.text(match_at + m / 2, len(algos) + 0.25, 'match: "money in"', ha="center", va="center",
            fontsize=8, color="#c4501a")
    ax.set_xlim(-0.5, length + 0.5)
    ax.set_ylim(len(algos) + 0.6, -1.0)
    ax.axis("off")
    ax.set_title("Which text positions each method compares (darker = compared more often; blank = skipped)",
                 loc="left", fontsize=9.5, color=TEXT, pad=4)
    save(fig, "fig1_trace.png")


def fig_scaling(times):
    kinds = ["english", "dna", "binary"]
    m = 16
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3), sharey=True)
    slopes = {}
    for ax, kind in zip(axes, kinds):
        for algo in FOUR + ["builtin_find"]:
            ns = sorted({k[1] for k in times if k[0] == kind and k[2] == m and k[3] == algo})
            ys = [times[(kind, n, m, algo)] for n in ns]
            plot_line(ax, ns, ys, algo)
            slopes[(kind, algo)] = slope(ns, ys)
        ns_ref = [1e3, 1e6]
        style_axes(ax)
        ax.set_title(KIND_TITLE[kind], loc="left")
        ax.set_xlabel("text length n (log)")
        txt = "\n".join(f"{STYLE[a]['label']}: {slopes[(kind, a)]:.2f}" for a in FOUR)
        ax.text(0.03, 0.97, "slope\n" + txt, transform=ax.transAxes, va="top", fontsize=7.5, color=MUTED)
        del ns_ref
    axes[0].set_ylabel("time per search (ms, log)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("All four grow linearly with n on ordinary text (slope ≈ 1); m = 16, median of 5 patterns × 10 runs",
                 x=0.01, ha="left", fontsize=10, fontweight="bold", color=TEXT)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=8)
    save(fig, "fig2_scaling_n.png")
    return slopes


def fig_m(times, ratios, q_english):
    kinds = ["english", "dna", "binary"]
    n = max(k[1] for k in times)
    ms = [4, 16, 64, 256]
    theory_bf = {"english": 1 / (1 - q_english), "dna": 1 / (1 - 1 / 4), "binary": 2.0}
    fig, axes = plt.subplots(2, 3, figsize=(10, 6.2), sharex=True)
    for col, kind in enumerate(kinds):
        ax = axes[0][col]
        for algo in ["brute_force", "kmp", "boyer_moore"]:
            ys = [ratios[(kind, n, m, algo)] for m in ms]
            plot_line(ax, ms, ys, algo)
        ax.axhline(theory_bf[kind], color=REF, ls=":", lw=1.4)
        ax.text(4.3, theory_bf[kind] * 1.35, f"dotted = brute-force theory 1/(1−q) = {theory_bf[kind]:.3f}",
                fontsize=7, color=MUTED, ha="left", va="bottom")
        ax.plot(ms, [1 / m for m in ms], color=REF, ls="--", lw=1)
        ax.text(64, 1 / 64 * 0.62, "1/m", fontsize=7, color=MUTED, ha="center", va="top")
        rk = max(ratios[(kind, n, m, "rabin_karp")] for m in ms)
        ax.text(4.2, 0.0042, f"Rabin-Karp: at most {rk:.3f} (only on hash hits)", fontsize=7,
                color=STYLE["rabin_karp"]["color"], va="bottom")
        style_axes(ax)
        ax.set_ylim(0.003, 4)
        ax.set_title(KIND_TITLE[kind], loc="left")
        ax2 = axes[1][col]
        for algo in FOUR:
            plot_line(ax2, ms, [times[(kind, n, m, algo)] for m in ms], algo)
        style_axes(ax2, logy=False)
        ax2.set_ylim(0, None)
        ax2.set_xlabel("pattern length m (log)")
        ax2.set_xticks(ms)
        ax2.set_xticklabels([str(m) for m in ms])
        ax2.minorticks_off()
        ax.minorticks_off()
    axes[0][0].set_ylabel("character comparisons\nper text char (log)")
    axes[1][0].set_ylabel("time per search (ms)")
    handles, labels = axes[1][0].get_legend_handles_labels()
    fig.suptitle(f"Fewer comparisons is not always faster: Rabin-Karp compares least but is slowest (n = {n:,})",
                 x=0.01, ha="left", fontsize=10, fontweight="bold", color=TEXT)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8)
    save(fig, "fig3_pattern_length.png")


def fig_worst(rows):
    cases = [("w1", "w1: text aaa…a, pattern aa…ab"), ("w2", "w2: text aaa…a, pattern aa…a"),
             ("w3", "w3: text (aa…ac)*, pattern aa…ab")]
    n = max(int(r["n"]) for r in rows)
    ms = [4, 16, 64, 256]
    by = {(r["case"], int(r["n"]), int(r["m"]), r["algo"]): int(r["cmp"]) for r in rows}
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    for ax, (case, title) in zip(axes, cases):
        for algo in ["rabin_karp", "boyer_moore", "brute_force", "kmp", "boyer_moore_galil"]:
            pts = [(m, by[(case, n, m, algo)] / n) for m in ms if by[(case, n, m, algo)] > 0]
            if pts:
                plot_line(ax, [p[0] for p in pts], [p[1] for p in pts], algo)
        ax.plot(ms, ms, color=REF, ls=":", lw=1.4)
        if case != "w2":
            ax.text(5, 120, "dotted: m per char = O(nm)", fontsize=7, color=MUTED)
        ax.axhline(2, color=REF, ls="--", lw=1)
        ax.text(30, 3.0, "2 = KMP bound", fontsize=7, color=MUTED, ha="center")
        style_axes(ax)
        ax.set_ylim(1e-3, 600)
        ax.set_xticks(ms)
        ax.set_xticklabels([str(m) for m in ms])
        ax.minorticks_off()
        ax.set_title(title, loc="left", fontsize=9)
        ax.set_xlabel("pattern length m (log)")
    axes[0].set_ylabel("comparisons per text char (log)")
    axes[0].text(256, 0.003, "Rabin-Karp: 0 (no hash hit)", fontsize=7, ha="right",
                 color=STYLE["rabin_karp"]["color"])
    axes[2].text(256, 0.0015, "Rabin-Karp: 0 (no hash hit)", fontsize=7, ha="right",
                 color=STYLE["rabin_karp"]["color"])
    axes[1].text(256, 0.5, "KMP = BM + Galil = 1", fontsize=7, ha="right", va="top", color=MUTED)
    axes[1].text(4.5, 70, "brute force = Boyer-Moore\n= Rabin-Karp = m per char",
                 fontsize=7, color=MUTED)
    axes[0].text(256, 0.5, "Boyer-Moore = BM + Galil = 1", fontsize=7, ha="right", va="top", color=MUTED)
    axes[2].text(4.5, 0.012, "Boyer-Moore = BM + Galil", fontsize=7, color=MUTED)
    handles, labels = axes[0].get_legend_handles_labels()
    order = [labels.index(STYLE[a]["label"]) for a in ["brute_force", "kmp", "boyer_moore", "boyer_moore_galil"]]
    handles = [handles[i] for i in order] + [axes[1].get_legend_handles_labels()[0][0]]
    labels = [labels[i] for i in order] + [STYLE["rabin_karp"]["label"]]
    fig.suptitle(f"Each method has its own worst input (n = {n:,})",
                 x=0.01, ha="left", fontsize=10, fontweight="bold", color=TEXT)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=8)
    save(fig, "fig4_worst_case.png")


def fig_hash(rows):
    by = defaultdict(list)
    for r in rows:
        windows = int(r["windows"])
        by[(r["kind"], int(r["mod"]))].append((int(r["spurious"]) / windows, int(r["ns_median"]) / 1e6))
    mods = sorted({k[1] for k in by})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.3))
    for kind, ls in [("english", "-"), ("dna", "--")]:
        sp = [statistics.mean(x[0] for x in by[(kind, q)]) for q in mods]
        tm = [med([x[1] for x in by[(kind, q)]]) for q in mods]
        label = "English" if kind == "english" else "DNA"
        keep = [(q, v) for q, v in zip(mods, sp) if v > 0]
        axes[0].plot([k[0] for k in keep], [k[1] for k in keep], color=STYLE["rabin_karp"]["color"], ls=ls,
                     marker="D", ms=4, lw=2, label=label)
        axes[1].plot(mods, tm, color=STYLE["rabin_karp"]["color"], ls=ls, marker="D", ms=4, lw=2, label=label)
    axes[0].plot(mods, [1 / q for q in mods], color=REF, ls=":", lw=1.2)
    axes[0].text(1500, 1 / 1500 * 2.2, "1/q", fontsize=7.5, color=MUTED)
    style_axes(axes[0])
    axes[0].set_ylim(3e-7, 1.5)
    axes[0].text(1e9, 1.2e-6, "q = 10^9+7:\nno spurious hit", fontsize=7, color=MUTED, ha="right")
    axes[0].set_title("Spurious hits per window", loc="left")
    axes[0].set_xlabel("modulus q (log)")
    axes[0].set_ylabel("share of windows (log)")
    axes[0].legend(fontsize=8)
    style_axes(axes[1], logy=False)
    axes[1].set_ylim(0, None)
    axes[1].set_title(f"Search time barely moves (ms), n = {int(rows[0]['n']):,}, m = 16", loc="left")
    axes[1].legend(fontsize=8)
    axes[1].set_xlabel("modulus q (log)")
    fig.suptitle("A small modulus makes Rabin-Karp check false matches (≈ 1/q of windows), yet time barely changes",
                 x=0.01, ha="left", fontsize=10, fontweight="bold", color=TEXT)
    fig.tight_layout()
    save(fig, "fig5_rabin_karp_modulus.png")


def small_times(rows):
    per = defaultdict(list)
    for r in rows:
        if r["what"] == "search":
            per[(int(r["n"]), int(r["m"]), r["algo"], r["pattern"])].append(int(r["ns"]))
    by = defaultdict(list)
    for (n, m, algo, _), v in per.items():
        by[(n, m, algo)].append(med(v))
    return {k: med(v) / 1e3 for k, v in by.items()}  # µs


def pre_times(rows):
    by = defaultdict(list)
    for r in rows:
        if r["what"] == "preprocess":
            by[(int(r["m"]), r["algo"])].append(int(r["ns"]))
    return {k: med(v) / 1e3 for k, v in by.items()}  # µs


def fig_small(st):
    ms = [4, 16, 64]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
    for ax, m in zip(axes, ms):
        ns = sorted({k[0] for k in st if k[1] == m})
        for algo in FOUR:
            ys = [st[(n, m, algo)] / st[(n, m, "brute_force")] for n in ns]
            plot_line(ax, ns, ys, algo)
        ax.axhline(1, color=REF, ls=":", lw=1)
        style_axes(ax, logy=False)
        ax.set_title(f"English, m = {m}", loc="left")
        ax.set_xlabel("text length n (log)")
        ax.minorticks_off()
    axes[0].set_ylabel("time ÷ brute-force time")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.suptitle("On short texts, preprocessing can make the clever methods slower than brute force",
                 x=0.01, ha="left", fontsize=10, fontweight="bold", color=TEXT)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=8)
    save(fig, "fig6_small_inputs.png")


# ---------------------------------------------------------------------------
# 요약 표
# ---------------------------------------------------------------------------
def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def write_summary(times, ratios, pre_ratios, slopes, worst, hash_rows, memory, st, pt, q_english):
    L = ["# 결과 요약 (plots.py가 results/*.csv에서 자동으로 만든다)", ""]
    n = max(k[1] for k in times)
    wn = worst["n"]
    L += [f"## 1. 시간 (ms), n = {n:,}, 패턴별 반복의 중앙값 → 패턴들의 중앙값", ""]
    rows = []
    for kind in ["english", "dna", "binary"]:
        for m in [4, 16, 64, 256]:
            rows.append([kind, m] + [f"{times[(kind, n, m, a)]:.1f}" for a in FOUR + ["builtin_find"]])
    L += [md_table(["text", "m", "brute", "kmp", "bm", "rk", "str.find"], rows), ""]
    L += [f"## 2. 문자 비교 횟수 / n (n = {n:,}, 패턴 평균)", "",
          f"영어의 Σp² = {q_english:.4f}, 단순 비교 이론값 1/(1-q) = {1 / (1 - q_english):.3f}", ""]
    rows = []
    for kind in ["english", "dna", "binary"]:
        for m in [4, 16, 64, 256]:
            rows.append([kind, m] + [f"{ratios[(kind, n, m, a)]:.4f}" for a in FOUR]
                        + [f"{pre_ratios[(kind, n, m, 'kmp')] * n:.0f}", f"{pre_ratios[(kind, n, m, 'boyer_moore')] * n:.0f}"])
    L += [md_table(["text", "m", "brute", "kmp", "bm", "rk", "kmp pre", "bm pre"], rows), ""]
    L += ["## 3. log-log 기울기 (시간 vs n, m = 16, n = 1천 ~ 100만)", ""]
    rows = [[kind] + [f"{slopes[(kind, a)]:.2f}" for a in FOUR + ["builtin_find"]]
            for kind in ["english", "dna", "binary"]]
    L += [md_table(["text", "brute", "kmp", "bm", "rk", "str.find"], rows), ""]
    L += [f"## 4. 최악 입력: 비교 횟수 / n, 시간 (ms), n = {wn:,}", ""]
    rows = []
    for case in ["w1", "w2", "w3"]:
        for m in [4, 16, 64, 256]:
            cells = []
            for a in FOUR + ["boyer_moore_galil"]:
                cells.append(f"{worst['cmp'][(case, m, a)] / wn:.2f} / {worst['time'][(case, m, a)]:.1f}")
            rows.append([case, m] + cells)
    L += [md_table(["case", "m", "brute", "kmp", "bm", "rk", "bm+galil"], rows), ""]
    kmp_max = {(c, m): worst["max"][(c, m)] for c in ["w3"] for m in [4, 16, 64, 256]}
    L += ["KMP 한 글자 최대 비교 (w3): " + ", ".join(f"m={m}: {v}" for (c, m), v in kmp_max.items()), ""]
    L += [f"## 5. 라빈-카프 모듈러 q (n = {int(hash_rows[0]['n']):,}, m = 16, 패턴 3개)", ""]
    by = defaultdict(list)
    for r in hash_rows:
        by[(r["kind"], int(r["mod"]))].append(r)
    rows = []
    for (kind, q), rs in sorted(by.items()):
        rows.append([kind, f"{q:,}", f"{statistics.mean(int(r['spurious']) for r in rs):,.0f}",
                     f"{statistics.mean(int(r['spurious']) for r in rs) / int(rs[0]['windows']):.2e}",
                     f"{1 / q:.2e}", f"{statistics.mean(int(r['cmp']) for r in rs) / int(rs[0]['n']):.3f}",
                     f"{med([int(r['ns_median']) for r in rs]) / 1e6:.1f}"])
    L += [md_table(["text", "q", "spurious", "per window", "1/q", "cmp/n", "ms"], rows), ""]
    L += ["## 6. 메모리: tracemalloc 최대 사용량 (KiB) / 결과 리스트 몫 (KiB)", ""]
    rows = []
    for r in memory:
        rows.append([r["kind"], r["n"], r["m"], r["algo"], r["matches"],
                     f"{int(r['peak_bytes']) / 1024:.1f}", f"{int(r['output_bytes']) / 1024:.1f}"])
    L += [md_table(["text", "n", "m", "algo", "matches", "peak KiB", "output KiB"], rows), ""]
    L += ["## 7. 작은 입력: 시간 (µs), 영어", ""]
    rows = []
    for (nn, m) in sorted({(k[0], k[1]) for k in st}):
        rows.append([nn, m] + [f"{st[(nn, m, a)]:.1f}" for a in FOUR])
    L += [md_table(["n", "m", "brute", "kmp", "bm", "rk"], rows), ""]
    L += ["전처리만 (µs): " + "; ".join(f"m={m} " + ", ".join(f"{a}={pt[(m, a)]:.2f}" for a in ["kmp", "boyer_moore", "rabin_karp"])
                                       for m in [4, 16, 64, 256]), ""]
    (FIGURES / "RESULTS.md").write_text("\n".join(L), encoding="utf-8")
    print("  -> figures/RESULTS.md")


def english_q():
    from collections import Counter
    text = (ROOT / "data" / "moby_dick.txt").read_text(encoding="ascii")
    c = Counter(text)
    return sum((v / len(text)) ** 2 for v in c.values())


def main():
    q_english = english_q()
    main_rows, count_rows = read("main"), read("count")
    times = main_times(main_rows)
    ratios = count_ratio(count_rows)
    pre_ratios = count_ratio(count_rows, "pre")
    fig_trace(read("trace"))
    slopes = fig_scaling(times)
    fig_m(times, ratios, q_english)
    wc = read("worst_count")
    fig_worst(wc)
    wt = read("worst_time")
    wn = max(int(r["n"]) for r in wc)
    per = defaultdict(list)
    for r in wt:
        if int(r["n"]) == wn:
            per[(r["case"], int(r["m"]), r["algo"])].append(int(r["ns"]))
    worst = {
        "n": wn,
        "cmp": {(r["case"], int(r["m"]), r["algo"]): int(r["cmp"]) for r in wc if int(r["n"]) == wn},
        "time": {k: med(v) / 1e6 for k, v in per.items()},
        "max": {(r["case"], int(r["m"])): int(r["max_per_char"]) for r in wc
                if int(r["n"]) == wn and r["algo"] == "kmp"},
    }
    hash_rows = read("hash")
    fig_hash(hash_rows)
    small = read("small")
    st, pt = small_times(small), pre_times(small)
    fig_small(st)
    write_summary(times, ratios, pre_ratios, slopes, worst, hash_rows, read("memory"), st, pt, q_english)


if __name__ == "__main__":
    main()
