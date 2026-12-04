"""부분 문자열 검색

search(text, pattern) -> 패턴이 나오는 시작 위치 리스트 (겹치는 위치도 다 찾음)
"""


def _check(pattern):
    if len(pattern) == 0:
        raise ValueError("pattern must not be empty")


# 1. 단순 비교: 모든 시작 위치에서 왼쪽부터 비교, 틀리면 한 칸 이동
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


# 2. KMP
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
    # 텍스트 위치 i는 앞으로만 감. 틀리면 실패 함수로 패턴만 당긴다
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


# 3. 보이어-무어 (지금은 나쁜 문자 규칙만)
def bm_bad_char(pattern):
    # last[c] = 패턴에서 c가 마지막으로 나오는 위치 (없으면 -1로 봄)
    last = {}
    for k, c in enumerate(pattern):
        last[c] = k
    return last


def boyer_moore(text, pattern):
    # 오른쪽부터 비교. 틀린 텍스트 글자가 패턴에서 마지막으로 나오는 곳까지 민다
    _check(pattern)
    n, m = len(text), len(pattern)
    last = bm_bad_char(pattern)
    out = []
    s = 0
    while s <= n - m:
        j = m - 1
        while j >= 0 and pattern[j] == text[s + j]:
            j -= 1
        if j < 0:
            out.append(s)
            s += 1  # 다 맞으면 한 칸 (좋은 접미사 규칙을 넣으면 더 밀 수 있음)
        else:
            shift = j - last.get(text[s + j], -1)
            s += shift if shift > 1 else 1
    return out


# 4. 라빈-카프
RK_BASE = 256
RK_MOD = 1_000_000_007  # 큰 소수


def rabin_karp(text, pattern, base=RK_BASE, mod=RK_MOD):
    # 길이 m 창의 해시를 한 칸마다 갱신, 해시가 같을 때만 글자 비교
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


ALGORITHMS = {
    "brute_force": brute_force,
    "kmp": kmp,
    "boyer_moore": boyer_moore,
    "rabin_karp": rabin_karp,
}

LABELS = {
    "brute_force": "단순 비교",
    "kmp": "KMP",
    "boyer_moore": "보이어-무어",
    "rabin_karp": "라빈-카프",
}
