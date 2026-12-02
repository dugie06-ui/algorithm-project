"""비교 횟수 세는 버전. search.py랑 같은 순서로 비교함.

리턴: (위치 리스트, stats)
  cmp: 텍스트-패턴 글자 비교 횟수 / pre: 전처리 중 패턴끼리 비교 / windows: 맞대 본 위치 수
  table: 전처리 표 크기 / KMP max_per_char / RK hash_updates, hash_hits, spurious(가짜 일치)
trace에 리스트 넘기면 위치마다 비교 횟수 기록 (그림 1용)
"""

from search import RK_BASE, RK_MOD, bm_bad_char


def _check(pattern):
    if len(pattern) == 0:
        raise ValueError("pattern must not be empty")


def brute_force(text, pattern, trace=None):
    _check(pattern)
    n, m = len(text), len(pattern)
    out = []
    cmp = 0
    for i in range(n - m + 1):
        j = 0
        while j < m:
            cmp += 1
            if trace is not None:
                trace[i + j] += 1
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            out.append(i)
    stats = {"cmp": cmp, "pre": 0, "windows": max(n - m + 1, 0), "table": 0}
    return out, stats


def kmp_failure(pattern):
    m = len(pattern)
    fail = [0] * m
    k = 0
    pre = 0
    for q in range(1, m):
        c = pattern[q]
        while True:
            pre += 1
            if pattern[k] == c:
                k += 1
                break
            if k == 0:
                break
            k = fail[k - 1]
        fail[q] = k
    return fail, pre


def kmp(text, pattern, trace=None):
    _check(pattern)
    n, m = len(text), len(pattern)
    fail, pre = kmp_failure(pattern)
    out = []
    j = 0
    cmp = 0
    max_per_char = 0
    for i in range(n):
        c = text[i]
        here = 0
        while True:
            here += 1
            if pattern[j] == c:
                j += 1
                break
            if j == 0:
                break
            j = fail[j - 1]
        cmp += here
        if here > max_per_char:
            max_per_char = here
        if trace is not None:
            trace[i] += here
        if j == m:
            out.append(i - m + 1)
            j = fail[m - 1]
    stats = {"cmp": cmp, "pre": pre, "windows": n, "table": m,
             "max_per_char": max_per_char}
    return out, stats


def bm_good_suffix(pattern):
    m = len(pattern)
    shift = [0] * (m + 1)
    border = [0] * (m + 1)
    i, j = m, m + 1
    border[i] = j
    pre = 0
    while i > 0:
        while j <= m:
            pre += 1
            if pattern[i - 1] == pattern[j - 1]:
                break
            if shift[j] == 0:
                shift[j] = j - i
            j = border[j]
        i -= 1
        j -= 1
        border[i] = j
    j = border[0]
    for i in range(m + 1):
        if shift[i] == 0:
            shift[i] = j
        if i == j:
            j = border[j]
    return shift, pre


def _boyer_moore(text, pattern, galil, trace):
    _check(pattern)
    n, m = len(text), len(pattern)
    last = bm_bad_char(pattern)
    gs, pre = bm_good_suffix(pattern)
    period = gs[0]
    out = []
    s = 0
    lo = 0
    cmp = 0
    windows = 0
    while s <= n - m:
        windows += 1
        j = m - 1
        while j >= lo:
            cmp += 1
            if trace is not None:
                trace[s + j] += 1
            if pattern[j] != text[s + j]:
                break
            j -= 1
        if j < lo:
            out.append(s)
            s += period
            if galil:
                lo = m - period
        else:
            bc = j - last.get(text[s + j], -1)
            g = gs[j + 1]
            s += bc if bc > g else g
            lo = 0
    stats = {"cmp": cmp, "pre": pre, "windows": windows,
             "table": len(last) + len(gs)}
    return out, stats


def boyer_moore(text, pattern, trace=None):
    return _boyer_moore(text, pattern, False, trace)


def boyer_moore_galil(text, pattern, trace=None):
    return _boyer_moore(text, pattern, True, trace)


def rabin_karp(text, pattern, base=RK_BASE, mod=RK_MOD, trace=None):
    _check(pattern)
    n, m = len(text), len(pattern)
    if m > n:
        return [], {"cmp": 0, "pre": 0, "windows": 0, "table": 0,
                    "hash_updates": 0, "hash_hits": 0, "spurious": 0}
    high = pow(base, m - 1, mod)
    hp = hw = 0
    for k in range(m):
        hp = (hp * base + ord(pattern[k])) % mod
        hw = (hw * base + ord(text[k])) % mod
    out = []
    last = n - m
    cmp = 0
    updates = 0
    hits = 0
    spurious = 0
    for i in range(last + 1):
        if hw == hp:
            hits += 1
            j = 0
            while j < m:
                cmp += 1
                if trace is not None:
                    trace[i + j] += 1
                if text[i + j] != pattern[j]:
                    break
                j += 1
            if j == m:
                out.append(i)
            else:
                spurious += 1
        if i < last:
            hw = ((hw - ord(text[i]) * high) * base + ord(text[i + m])) % mod
            updates += 1
    stats = {"cmp": cmp, "pre": 0, "windows": last + 1, "table": 0,
             "hash_updates": updates, "hash_hits": hits, "spurious": spurious}
    return out, stats


ALGORITHMS = {
    "brute_force": brute_force,
    "kmp": kmp,
    "boyer_moore": boyer_moore,
    "rabin_karp": rabin_karp,
}

EXTRA = {
    "boyer_moore_galil": boyer_moore_galil,
}
