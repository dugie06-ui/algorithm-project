"""문자열 검색 4가지 - 시간 잴 때 쓰는 버전 (카운터 없음)

search(text, pattern) -> 패턴 시작 위치 리스트 (겹치는 것도 다 찾음)
비교 횟수 세는 버전은 counted.py
슬라이싱(text[i:i+m] == pattern)은 C로 돌아서 안 씀. 다 한 글자씩 비교.
"""


def _check(pattern):
    if len(pattern) == 0:
        raise ValueError("pattern must not be empty")


# 1. 단순 비교 (Brute Force)
def brute_force(text, pattern):
    _check(pattern)
    n, m = len(text), len(pattern)
    out = []
    for i in range(n - m + 1):
        j = 0
        while j < m and text[i + j] == pattern[j]:
            j += 1
        if j == m:
            out.append(i)
    return out


# 2. KMP (Knuth-Morris-Pratt)
def kmp_failure(pattern):
    # fail[q] = pattern[0..q]에서 접두사 = 접미사인 가장 긴 길이 (자기 자신 빼고)
    m = len(pattern)
    fail = [0] * m
    k = 0
    for q in range(1, m):
        c = pattern[q]
        while True:
            if pattern[k] == c:
                k += 1
                break
            if k == 0:
                break
            k = fail[k - 1]
        fail[q] = k
    return fail


def kmp(text, pattern):
    _check(pattern)
    n, m = len(text), len(pattern)
    fail = kmp_failure(pattern)
    out = []
    j = 0
    for i in range(n):
        c = text[i]
        while True:
            if pattern[j] == c:
                j += 1
                break
            if j == 0:
                break
            j = fail[j - 1]
        if j == m:
            out.append(i - m + 1)
            j = fail[m - 1]
    return out


# 3. 보이어-무어 (Boyer-Moore): 나쁜 문자 규칙 + 강한 좋은 접미사 규칙
def bm_bad_char(pattern):
    # last[c] = 패턴에서 c가 마지막으로 나오는 위치 (없으면 -1로 봄)
    last = {}
    for k, c in enumerate(pattern):
        last[c] = k
    return last


def bm_good_suffix(pattern):
    # 좋은 접미사 이동표 (길이 m+1)
    # shift[j+1]: pattern[j]에서 틀렸을 때 이동 거리, shift[0]: 다 맞았을 때 (= 주기)
    # 만드는 방법은 Charras & Lecroq 책(Handbook of Exact String Matching Algorithms) 참고
    m = len(pattern)
    shift = [0] * (m + 1)
    border = [0] * (m + 1)
    i, j = m, m + 1
    border[i] = j
    while i > 0:
        # 맞은 꼬리가 패턴 안 다른 곳에 또 나오는 경우
        while j <= m and pattern[i - 1] != pattern[j - 1]:
            if shift[j] == 0:
                shift[j] = j - i
            j = border[j]
        i -= 1
        j -= 1
        border[i] = j
    # 꼬리 일부만 접두사랑 겹치는 경우
    j = border[0]
    for i in range(m + 1):
        if shift[i] == 0:
            shift[i] = j
        if i == j:
            j = border[j]
    return shift


def boyer_moore(text, pattern):
    # 오른쪽부터 비교, 두 규칙 중 큰 쪽으로 이동. 모든 위치를 찾으면 a^n, a^m에서 O(nm)
    _check(pattern)
    n, m = len(text), len(pattern)
    last = bm_bad_char(pattern)
    gs = bm_good_suffix(pattern)
    out = []
    s = 0
    while s <= n - m:
        j = m - 1
        while j >= 0 and pattern[j] == text[s + j]:
            j -= 1
        if j < 0:
            out.append(s)
            s += gs[0]
        else:
            bc = j - last.get(text[s + j], -1)
            g = gs[j + 1]
            s += bc if bc > g else g
    return out


def boyer_moore_galil(text, pattern):
    # BM + Galil 규칙 (최악 입력 실험용)
    # 다 맞은 뒤 주기 p만큼 밀면 앞쪽 m-p 글자는 이미 맞는 걸 아니까 다시 안 봄
    _check(pattern)
    n, m = len(text), len(pattern)
    last = bm_bad_char(pattern)
    gs = bm_good_suffix(pattern)
    period = gs[0]
    out = []
    s = 0
    lo = 0  # pattern[0:lo]는 이미 맞음
    while s <= n - m:
        j = m - 1
        while j >= lo and pattern[j] == text[s + j]:
            j -= 1
        if j < lo:
            out.append(s)
            s += period
            lo = m - period
        else:
            bc = j - last.get(text[s + j], -1)
            g = gs[j + 1]
            s += bc if bc > g else g
            lo = 0
    return out


# 4. 라빈-카프 (Rabin-Karp)
RK_BASE = 256
RK_MOD = 1_000_000_007  # 소수 (hash 실험에서는 작게 바꿔 봄)


def rabin_karp(text, pattern, base=RK_BASE, mod=RK_MOD):
    _check(pattern)
    n, m = len(text), len(pattern)
    if m > n:
        return []
    high = pow(base, m - 1, mod)  # 빠지는 글자 가중치
    hp = hw = 0
    for k in range(m):
        hp = (hp * base + ord(pattern[k])) % mod
        hw = (hw * base + ord(text[k])) % mod
    out = []
    last = n - m
    for i in range(last + 1):
        if hw == hp:
            j = 0
            while j < m and text[i + j] == pattern[j]:
                j += 1
            if j == m:
                out.append(i)
        if i < last:
            hw = ((hw - ord(text[i]) * high) * base + ord(text[i + m])) % mod
    return out


# 참고용: 내장 str.find (정답 확인용, 비교 대상 아님)
def builtin_find(text, pattern):
    # str.find를 계속 불러서 겹치는 위치까지 다 찾음
    _check(pattern)
    out = []
    i = text.find(pattern)
    while i != -1:
        out.append(i)
        i = text.find(pattern, i + 1)
    return out


ALGORITHMS = {
    "brute_force": brute_force,
    "kmp": kmp,
    "boyer_moore": boyer_moore,
    "rabin_karp": rabin_karp,
}

EXTRA = {
    "boyer_moore_galil": boyer_moore_galil,
    "builtin_find": builtin_find,
}

LABELS = {
    "brute_force": "단순 비교",
    "kmp": "KMP",
    "boyer_moore": "보이어-무어",
    "rabin_karp": "라빈-카프",
    "boyer_moore_galil": "보이어-무어 + Galil",
    "builtin_find": "str.find (내장)",
}
