"""보이어-무어의 이동 거리를 두 규칙으로 나눠 본다 (보고서 5.2절).

창마다 나쁜 문자 이동과 좋은 접미사 이동을 각각 계산하고, 어느 쪽이 더 컸는지 센다.
텍스트 길이 20만, 텍스트에서 잘라 낸 패턴 하나 (inputs.patterns_for의 첫 패턴).

실행: python3 scripts/bm_shift_sources.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import inputs  # noqa: E402
import search  # noqa: E402


def shift_sources(text, pattern):
    n, m = len(text), len(pattern)
    last = search.bm_bad_char(pattern)
    gs = search.bm_good_suffix(pattern)
    s = windows = gs_wins = 0
    sum_bc = sum_gs = 0
    while s <= n - m:
        windows += 1
        j = m - 1
        while j >= 0 and pattern[j] == text[s + j]:
            j -= 1
        if j < 0:
            s += gs[0]
            continue
        bc = j - last.get(text[s + j], -1)
        g = gs[j + 1]
        sum_bc += max(bc, 1)
        sum_gs += g
        gs_wins += g > bc
        s += bc if bc > g else g
    return n / windows, sum_bc / windows, sum_gs / windows, gs_wins / windows


if __name__ == "__main__":
    print(f"{'text':8}{'m':>5}{'avg shift':>11}{'avg bad-char':>14}{'avg good-suffix':>17}{'good-suffix wins':>18}")
    for kind in ["english", "dna", "binary"]:
        text = inputs.text_for(kind, 200_000)
        for m in [16, 256]:
            pattern = inputs.patterns_for(text, m, 1)[0]
            avg, bc, g, wins = shift_sources(text, pattern)
            print(f"{kind:8}{m:>5}{avg:>11.1f}{bc:>14.1f}{g:>17.1f}{wins:>17.0%}")
