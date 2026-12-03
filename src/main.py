"""make run: 중간발표 예시로 두 방식이 같은 위치를 찾는지 보기"""

import search

EXAMPLES = [
    ("ABABDABACDABABCABAB", "ABABC"),
    ("aaaa", "aa"),
]

if __name__ == "__main__":
    for text, pattern in EXAMPLES:
        print(f"text = {text!r}, pattern = {pattern!r}")
        for name, fn in search.ALGORITHMS.items():
            print(f"  {search.LABELS[name]:<6} -> {fn(text, pattern)}")
    print("KMP 실패 함수 (ABABC):", search.kmp_failure("ABABC"))
