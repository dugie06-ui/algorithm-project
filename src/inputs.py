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


ALPHABETS = {"dna": "ACGT", "binary": "ab"}

# 실제 DNA (12/7). scripts/get_dna.py로 받은 100만 글자씩. 앞 n글자를 쓴다
REAL_DNA = {"bacteria": ROOT / "data" / "dna_bacteria.txt", "human": ROOT / "data" / "dna_human.txt"}
_real = {}


def text_for(kind, n, seed=2026):
    # english: 모비 딕 앞 n글자 / dna, binary: 글자를 같은 확률로 뽑은 무작위 문자열
    # bacteria, human: 실제 DNA 앞 n글자
    if kind == "english":
        return english_text(n)
    if kind in REAL_DNA:
        if kind not in _real:
            _real[kind] = REAL_DNA[kind].read_text(encoding="ascii")
        if n > len(_real[kind]):
            raise ValueError(f"{kind}: n = {n:,} is longer than the data")
        return _real[kind][:n]
    rng = random.Random(f"{kind}-{n}-{seed}")
    return "".join(rng.choices(ALPHABETS[kind], k=n))


def patterns_for(text, m, count, seed=2026):
    # 텍스트에서 랜덤 위치로 잘라 냄 -> 무조건 한 번은 나옴
    rng = random.Random(f"pattern-{len(text)}-{m}-{seed}")
    return [text[p:p + m] for p in (rng.randrange(len(text) - m + 1) for _ in range(count))]


# 최악 입력 (12/6). 텍스트는 a만 n개, 패턴만 다르다.
#   w1  a…ab  중간발표의 최악 입력. 단순 비교는 위치마다 m번 비교
#   w3  a…a   모든 위치가 답. 다 맞은 뒤 한 칸씩만 밀리는 방식은 위치마다 m번 비교
WORST = {"w1": "a…ab (중간발표 최악 입력)", "w3": "a…a (전부 일치)"}


def worst_case(kind, n, m):
    text = "a" * n
    if kind == "w1":
        return text, "a" * (m - 1) + "b"
    if kind == "w3":
        return text, "a" * m
    raise ValueError(kind)
