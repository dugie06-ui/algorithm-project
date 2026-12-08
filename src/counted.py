"""비교 횟수 세는 버전. search.py랑 같은 순서로 비교한다.

리턴: (위치 리스트, stats)
  cmp      검색 중 텍스트 글자와 패턴 글자를 비교한 횟수
  pre      전처리 중 패턴 글자끼리 비교한 횟수 (KMP 실패 함수, BM 좋은 접미사 표)
  windows  패턴을 맞대 본 위치 수 (KMP는 읽은 텍스트 글자 수)
  라빈-카프는 hash_hits(해시가 같아 비교를 시작한 횟수), spurious(해시만 같고 틀린 횟수)도 센다
trace에 리스트를 넘기면 비교한 텍스트 위치를 비교할 때마다 넣는다 (12/8, 그림 1용)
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
                trace.append(i + j)
            if text[i + j] != pattern[j]:
                break
            j += 1
        if j == m:
            out.append(i)
    return out, {"cmp": cmp, "pre": 0, "windows": max(n - m + 1, 0)}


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
    for i in range(n):
        c = text[i]
        while True:
            cmp += 1
            if trace is not None:
                trace.append(i)
            if pattern[j] == c:
                j += 1
                break
            if j == 0:
                break
            j = fail[j - 1]
        if j == m:
            out.append(i - m + 1)
            j = fail[m - 1]
    return out, {"cmp": cmp, "pre": pre, "windows": n}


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


def boyer_moore(text, pattern, trace=None):
    _check(pattern)
    n, m = len(text), len(pattern)
    last = bm_bad_char(pattern)
    gs, pre = bm_good_suffix(pattern)
    out = []
    s = 0
    cmp = windows = 0
    while s <= n - m:
        windows += 1
        j = m - 1
        while j >= 0:
            cmp += 1
            if trace is not None:
                trace.append(s + j)
            if pattern[j] != text[s + j]:
                break
            j -= 1
        if j < 0:
            out.append(s)
            s += gs[0]
        else:
            bc = j - last.get(text[s + j], -1)
            g = gs[j + 1]
            s += bc if bc > g else g
    return out, {"cmp": cmp, "pre": pre, "windows": windows}


def boyer_moore_bc(text, pattern, trace=None):
    _check(pattern)
    n, m = len(text), len(pattern)
    last = bm_bad_char(pattern)
    out = []
    s = 0
    cmp = windows = 0
    while s <= n - m:
        windows += 1
        j = m - 1
        while j >= 0:
            cmp += 1
            if trace is not None:
                trace.append(s + j)
            if pattern[j] != text[s + j]:
                break
            j -= 1
        if j < 0:
            out.append(s)
            s += 1
        else:
            shift = j - last.get(text[s + j], -1)
            s += shift if shift > 1 else 1
    return out, {"cmp": cmp, "pre": 0, "windows": windows}


def rabin_karp(text, pattern, base=RK_BASE, mod=RK_MOD, trace=None):
    _check(pattern)
    n, m = len(text), len(pattern)
    if m > n:
        return [], {"cmp": 0, "pre": 0, "windows": 0, "hash_hits": 0, "spurious": 0}
    high = pow(base, m - 1, mod)
    hp = hw = 0
    for k in range(m):
        hp = (hp * base + ord(pattern[k])) % mod
        hw = (hw * base + ord(text[k])) % mod
    out = []
    last = n - m
    cmp = hits = spurious = 0
    for i in range(last + 1):
        if hw == hp:
            hits += 1
            j = 0
            while j < m:
                cmp += 1
                if trace is not None:
                    trace.append(i + j)
                if text[i + j] != pattern[j]:
                    break
                j += 1
            if j == m:
                out.append(i)
            else:
                spurious += 1
        if i < last:
            hw = ((hw - ord(text[i]) * high) * base + ord(text[i + m])) % mod
    return out, {"cmp": cmp, "pre": 0, "windows": last + 1, "hash_hits": hits, "spurious": spurious}


ALGORITHMS = {
    "brute_force": brute_force,
    "kmp": kmp,
    "boyer_moore": boyer_moore,
    "rabin_karp": rabin_karp,
}

EXTRA = {
    "boyer_moore_bc": boyer_moore_bc,
}
