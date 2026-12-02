"""실행 예: make run

중간 발표의 예시와 『모비 딕』 전체(122만 글자)에서 네 방식을 돌려
찾은 위치, 문자 비교 횟수, 걸린 시간을 나란히 보여 준다.
"""

import time

import counted
import inputs
import search


def width(s):
    """터미널에서 한글은 두 칸을 차지한다."""
    return sum(2 if ord(ch) > 127 else 1 for ch in s)


def fit(s, w, right=False):
    pad = " " * max(w - width(s), 0)
    return pad + s if right else s + pad


def show(title, text, pattern):
    shown = pattern if len(pattern) <= 20 else pattern[:8] + "..." + pattern[-4:]
    print(f"\n{title}")
    print(f"  텍스트 길이 n = {len(text):,}, 패턴 = {shown!r} (m = {len(pattern)})")
    cols = [("방식", 12, False), ("찾은 위치", 24, True), ("문자 비교", 13, True),
            ("비교/n", 9, True), ("시간", 11, True)]
    print("  " + "".join(fit(name, w, r) for name, w, r in cols))
    for algo, fn in search.ALGORITHMS.items():
        t0 = time.perf_counter()
        out = fn(text, pattern)
        ms = (time.perf_counter() - t0) * 1000
        _, st = counted.ALGORITHMS[algo](text, pattern)
        where = str(out) if len(out) <= 3 else f"{len(out):,}곳 {out[:2]}..."
        cells = [search.LABELS[algo], where, f"{st['cmp']:,}",
                 f"{st['cmp'] / len(text):.3f}", f"{ms:.1f} ms"]
        print("  " + "".join(fit(c, w, r) for c, (_, w, r) in zip(cells, cols)))


if __name__ == "__main__":
    show("중간 발표 예시", "ABABDABACDABABCABAB", "ABABC")
    show("모비 딕 전체에서 'white whale'", inputs.english_text(), "white whale")
    show("최악 입력 w2: a^100000에서 a^64 찾기", "a" * 100_000, "a" * 64)
