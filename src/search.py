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


ALGORITHMS = {
    "brute_force": brute_force,
    "kmp": kmp,
}

LABELS = {
    "brute_force": "단순 비교",
    "kmp": "KMP",
}
