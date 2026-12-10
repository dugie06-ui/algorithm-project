"""보고서 그림 다섯 개 (12/8). results/의 CSV로만 그린다.

  python3 src/plots.py     # -> figures/fig1~fig5 (.png)

그림 1  비교한 텍스트 위치 (『모비 딕』 첫 문단 일부에서 "money in" 찾기)
그림 2  텍스트 종류별 시간 (n = 100만, 패턴 길이에 따라)
그림 3  비교 횟수와 시간 (n = 100만, 점 하나 = 조건 하나)
그림 4  짧은 텍스트에서 BM ÷ 단순 비교 (재기 직전 쓰레기 정리 함/안 함)
그림 5  재기 전에 낸 예측과 실제 시간 (12/6 최악 입력, 12/7 짧은 텍스트·실제 DNA)
(번호는 보고서에 나오는 순서)
"""

import csv
import json
import os
import statistics as st
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import counted  # noqa: E402
import extra  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
# 결과 폴더. 보통은 results/, 재현 실행(make reproduce)은 RESULTS_DIR=results/codespaces
RESULTS = ROOT / os.environ.get("RESULTS_DIR", "results")
FIG = ROOT / os.environ.get("FIG_DIR", "figures")

ORDER = ["brute_force", "kmp", "boyer_moore", "boyer_moore_bc", "rabin_karp"]
NAME = {"brute_force": "단순 비교", "kmp": "KMP", "boyer_moore": "보이어-무어",
        "boyer_moore_bc": "BM(나쁜 문자만)", "rabin_karp": "라빈-카프"}
# 방식마다 색을 고정한다 (그림이 달라도 같은 방식은 같은 색). 모양도 달리해서 색만으로 구분하지 않게
COLOR = {"brute_force": "#257de0", "kmp": "#f47230", "boyer_moore": "#00b894",
         "boyer_moore_bc": "#f2a600", "rabin_karp": "#ee7fac"}
MARK = {"brute_force": "o", "kmp": "s", "boyer_moore": "^", "boyer_moore_bc": "v", "rabin_karp": "D"}
KIND = {"english": "영어", "dna": "DNA (무작위)", "binary": "이진 (a, b)"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def korean_font():
    """한글이 나오는 글꼴 이름. 같은 Noto CJK 파일이라도 matplotlib 3.10 이하는
    .ttc 안의 첫 글꼴(JP)만 읽어서 KR 이름을 못 찾는다 (12/10 Codespaces에서 그림 글자가
    네모로 나옴). JP도 한글 글자 모양은 같으므로 있는 것 중 앞에서부터 고른다."""
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in ("Noto Sans CJK KR", "Noto Sans CJK JP", "Noto Sans CJK SC", "Noto Sans KR"):
        if name in have:
            return name
    return "DejaVu Sans"


plt.rcParams.update({
    "font.family": korean_font(), "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "lines.linewidth": 1.5, "lines.markersize": 5, "savefig.dpi": 200, "savefig.bbox": "tight",
    "axes.unicode_minus": False,
})


def read(name):
    with open(RESULTS / name, newline="") as f:
        return list(csv.DictReader(f))


def summary():
    return {(r["kind"], int(r["n"]), int(r["m"]), r["algo"]): r for r in read("summary.csv")}


def legend_handles(algos):
    return [Line2D([], [], color=COLOR[a], marker=MARK[a], label=NAME[a]) for a in algos]


# ---------- 그림 1 ----------

def fig1():
    text = "having little or no money in my purse, and nothing particular"
    pattern = "money in"
    rows = ["brute_force", "kmp", "boyer_moore", "boyer_moore_bc", "rabin_karp"]
    fns = {**counted.ALGORITHMS, **counted.EXTRA}
    shades = ["#ffffff", "#9dc8f7", "#338ced", "#1757ac"]  # 0, 1, 2, 3번 이상
    fig, ax = plt.subplots(figsize=(6.6, 2.1))
    top = 0
    for r, algo in enumerate(rows):
        tr = []
        _, c = fns[algo](text, pattern, trace=tr)
        cnt = [tr.count(i) for i in range(len(text))]
        top = max(top, max(cnt))
        for i, k in enumerate(cnt):
            ax.add_patch(plt.Rectangle((i, r), 1, 1, facecolor=shades[min(k, 3)], edgecolor="#ffffff", linewidth=0.8))
        ax.text(len(text) + 0.6, r + 0.5, f"{c['cmp']}번", va="center", fontsize=7.5, color=INK)
    for i, ch in enumerate(text):
        ax.text(i + 0.5, -0.45, ch, ha="center", va="center", fontsize=6.5, family="monospace", color=INK)
    start = text.find(pattern)
    ax.add_patch(plt.Rectangle((start, -0.85), len(pattern), 0.8, fill=False, edgecolor=INK2, linewidth=0.8))
    ax.set_xlim(0, len(text) + 4)
    ax.set_ylim(len(rows), -1)
    ax.set_yticks([r + 0.5 for r in range(len(rows))], [NAME[a] for a in rows])
    ax.set_xticks([])
    ax.grid(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_visible(False)
    ax.tick_params(left=False)
    levels = [k for k in (1, 2, 3) if k <= top]
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=shades[k], edgecolor="#cccccc", linewidth=0.5) for k in levels]
    ax.legend(handles, [f"{k}번" if k < 3 else "3번 이상" for k in levels], title="그 위치를 비교한 횟수",
              ncol=len(levels), loc="upper center",
              bbox_to_anchor=(0.45, -0.02), fontsize=7.5, title_fontsize=7.5)
    fig.savefig(FIG / "fig1_trace.png")
    plt.close(fig)


# ---------- 그림 2 ----------

def fig2():
    s = summary()
    n = 1_000_000
    ms = [4, 16, 64, 256]
    fig, axes = plt.subplots(1, 3, figsize=(6.6, 2.5), sharey=True)
    for ax, kind in zip(axes, ["english", "dna", "binary"]):
        for a in ORDER:
            ys = [float(s[(kind, n, m, a)]["ns"]) / 1e6 for m in ms]
            ax.plot(ms, ys, color=COLOR[a], marker=MARK[a], label=NAME[a])
        ax.set_xscale("log", base=2)
        ax.set_xticks(ms, [str(m) for m in ms])
        ax.minorticks_off()
        ax.set_title(KIND[kind], color=INK)
        ax.set_xlabel("패턴 길이 m")
        ax.set_ylim(0, 220)
    axes[0].set_ylabel("검색 시간 (ms)")
    fig.legend(handles=legend_handles(ORDER), ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.08), fontsize=7.5)
    fig.tight_layout()
    fig.savefig(FIG / "fig2_time_by_text.png")
    plt.close(fig)


# ---------- 그림 3 ----------

def fig3():
    s = summary()
    n = 1_000_000
    corr = json.loads((RESULTS / "cost_model.json").read_text())["corr_time_cmp_all"]
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for a in ORDER:
        pts = [(float(s[(k, n, m, a)]["cmp"]) / n, float(s[(k, n, m, a)]["ns"]) / n)
               for k in ("english", "dna", "binary") for m in (4, 16, 64, 256)]
        ax.scatter([p[0] for p in pts], [p[1] for p in pts], color=COLOR[a], marker=MARK[a], s=26,
                   edgecolor="#ffffff", linewidth=0.6, label=NAME[a], zorder=3)
    ax.set_xlabel("텍스트 한 글자당 비교 횟수")
    ax.set_ylabel("텍스트 한 글자당 시간 (ns)")
    ax.set_xlim(-0.05, 2.15)
    ax.set_ylim(0, 230)
    ax.text(0.98, 0.04, f"상관계수 {corr:.2f}", transform=ax.transAxes, ha="right", fontsize=8, color=INK)
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=7.5, handletextpad=0.3)
    fig.savefig(FIG / "fig3_cmp_vs_time.png")
    plt.close(fig)


# ---------- 그림 5 ----------

def fig5():
    groups = []
    # 12/6 최악 입력: 12/5 모형으로 낸 예측 (라빈-카프는 단순 비교의 비교당 비용을 빌린 값)
    wt = {}
    for r in read("worst.csv"):
        wt.setdefault((r["kind"], int(r["n"]), int(r["m"]), r["algo"]), []).append(int(r["ns"]))
    pts = [(int(r["pred_ns_borrow"]), st.median(wt[(r["kind"], int(r["n"]), int(r["m"]), r["algo"])]))
           for r in read("worst_pred.csv")]
    groups.append(("12/6 최악 입력 (처음 모형)", "#257de0", "o", pts))
    # 12/7 짧은 텍스트: 고친 모형 + 전처리 시간, 재기 직전 정리함
    real = extra.medians(read("short_cold.csv"), ["kind", "n", "m", "algo"])
    pts = [(int(r["pred_ns_prep_cold"]), real[(r["kind"], r["n"], r["m"], r["algo"])]) for r in read("short_pred.csv")]
    groups.append(("12/7 짧은 텍스트 (고친 모형 + 전처리)", "#f47230", "s", pts))
    # 12/7 실제 DNA: 고친 모형
    real = extra.medians(read("real.csv"), ["kind", "n", "m", "algo"])
    pts = [(int(r["pred_ns"]), real[(r["kind"], r["n"], r["m"], r["algo"])]) for r in read("real_pred.csv")]
    groups.append(("12/7 실제 DNA (고친 모형)", "#00b894", "^", pts))

    fig, ax = plt.subplots(figsize=(4.6, 3.6))
    lo, hi = 3e3, 3e9
    xs = [lo, hi]
    ax.plot(xs, xs, color=INK2, linewidth=0.9, zorder=1)
    for f in (0.8, 1.2):
        ax.plot(xs, [x * f for x in xs], color=INK2, linewidth=0.6, linestyle=(0, (3, 3)), zorder=1)
    for label, color, mk, pts in groups:
        good = [p for p in pts if p[0] > 0]
        ax.scatter([p[1] for p in good], [p[0] for p in good], color=color, marker=mk, s=14,
                   edgecolor="#ffffff", linewidth=0.4, alpha=0.9, label=f"{label}  {len(good)}개", zorder=3)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ticks = [1e4, 1e5, 1e6, 1e7, 1e8, 1e9]
    labels = ["10 μs", "100 μs", "1 ms", "10 ms", "100 ms", "1 s"]
    ax.set_xticks(ticks, labels)
    ax.set_yticks(ticks, labels)
    ax.minorticks_off()
    ax.set_xlabel("실제 시간")
    ax.set_ylabel("재기 전에 낸 예측")
    ax.text(1.5e8, 4.2e7, "±20%", fontsize=7, color=INK2)
    ax.legend(loc="upper left", fontsize=7, markerscale=1.3, handletextpad=0.2)
    fig.savefig(FIG / "fig5_pred_vs_real.png")
    plt.close(fig)


# ---------- 그림 4 ----------

def fig4():
    cfg = extra.SHORT_CFG
    data = {mode: extra.medians(read(f"short_{mode}.csv"), ["kind", "n", "m", "algo"]) for mode in ("cold", "warm")}
    style = {"cold": ("-", "정리함"), "warm": ((0, (3, 2)), "안 함")}
    shade = {4: "#84b9f3", 256: "#1757ac"}
    fig, axes = plt.subplots(1, 3, figsize=(6.6, 2.5), sharey=True)
    for ax, kind in zip(axes, cfg["kinds"]):
        for m in (4, 256):
            for mode, t in data.items():
                ns = [n for n in cfg["ns"] if n >= m]
                ys = [t[(kind, str(n), str(m), "boyer_moore")] / t[(kind, str(n), str(m), "brute_force")] for n in ns]
                ax.plot(ns, ys, color=shade[m], linestyle=style[mode][0], marker="o", markersize=3.5)
        ax.axhline(1, color=INK2, linewidth=0.9, zorder=1)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks([100, 1000, 10000], ["100", "1천", "1만"])
        ax.set_yticks([0.1, 0.3, 1, 3], ["0.1", "0.3", "1", "3"])
        ax.minorticks_off()
        ax.set_title(KIND[kind], color=INK)
        ax.set_xlabel("텍스트 길이 n")
    axes[0].set_ylabel("BM ÷ 단순 비교 (시간)")
    axes[0].text(105, 0.085, "1보다 아래 = BM이 더 빠름", fontsize=6.5, color=INK2)
    handles = [Line2D([], [], color=shade[4], label="m = 4"), Line2D([], [], color=shade[256], label="m = 256"),
               Line2D([], [], color=INK2, linestyle="-", label="재기 직전 쓰레기 정리 함"),
               Line2D([], [], color=INK2, linestyle=(0, (3, 2)), label="안 함")]
    fig.legend(handles=handles, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.08), fontsize=7.5)
    fig.tight_layout()
    fig.savefig(FIG / "fig4_short_texts.png")
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    for f in (fig1, fig2, fig3, fig4, fig5):
        f()
        print(f"{f.__name__} done")


if __name__ == "__main__":
    main()
