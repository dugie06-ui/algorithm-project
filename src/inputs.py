"""실험 입력. 시드 고정이라 다시 돌려도 같은 입력.

english: 모비 딕 앞 n글자 / dna: ACGT 랜덤 / binary: ab 랜덤
w1: a^n 에서 a^(m-1)b    (단순 비교 최악)
w2: a^n 에서 a^m         (전부 일치)
w3: (a^(m-1)c) 반복에서 a^(m-1)b  (KMP가 c 하나를 m번 비교)
"""

import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGLISH_PATH = ROOT / "data" / "moby_dick.txt"

ALPHABETS = {"dna": "ACGT", "binary": "ab"}

_english_cache = None


def english_text():
    global _english_cache
    if _english_cache is None:
        _english_cache = ENGLISH_PATH.read_text(encoding="ascii")
    return _english_cache


def text_for(kind, n, seed=2026):
    if kind == "english":
        full = english_text()
        if n > len(full):
            raise ValueError(f"english text has only {len(full)} chars")
        return full[:n]
    if kind in ALPHABETS:
        rng = random.Random(f"{kind}-{n}-{seed}")
        return "".join(rng.choices(ALPHABETS[kind], k=n))
    raise ValueError(kind)


def patterns_for(text, m, count, seed=2026):
    # 텍스트에서 랜덤 위치로 잘라 냄 -> 무조건 한 번은 나옴
    rng = random.Random(f"pattern-{len(text)}-{m}-{seed}")
    return [text[p:p + m] for p in (rng.randrange(len(text) - m + 1) for _ in range(count))]


def worst_case(kind, n, m):
    if kind == "w1":
        return "a" * n, "a" * (m - 1) + "b"
    if kind == "w2":
        return "a" * n, "a" * m
    if kind == "w3":
        unit = "a" * (m - 1) + "c"
        return (unit * (n // m + 1))[:n], "a" * (m - 1) + "b"
    raise ValueError(kind)
