"""실험 입력. 시드 고정이라 다시 돌려도 같은 입력이 나온다."""

import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGLISH_PATH = ROOT / "data" / "moby_dick.txt"

_english = None


def english_text(n=None):
    # 모비 딕 앞 n글자 (n이 없으면 전체)
    global _english
    if _english is None:
        _english = ENGLISH_PATH.read_text(encoding="ascii")
    return _english if n is None else _english[:n]


def patterns_for(text, m, count, seed=2026):
    # 텍스트에서 랜덤 위치로 잘라 냄 -> 무조건 한 번은 나옴
    rng = random.Random(f"pattern-{len(text)}-{m}-{seed}")
    return [text[p:p + m] for p in (rng.randrange(len(text) - m + 1) for _ in range(count))]
