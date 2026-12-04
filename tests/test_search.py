"""정답 테스트 (make test)

정답 = 모든 시작 위치 i에서 text.startswith(pattern, i)로 직접 확인한 결과
"""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import search  # noqa: E402


def reference(text, pattern):
    return [i for i in range(len(text) - len(pattern) + 1) if text.startswith(pattern, i)]


class TestKnownCases(unittest.TestCase):
    CASES = [
        ("ABABDABACDABABCABAB", "ABABC", [10]),   # 중간발표 예시
        ("aaaa", "aa", [0, 1, 2]),                # 겹치는 위치도 다 찾음
        ("abababab", "abab", [0, 2, 4]),
        ("abc", "abc", [0]),                      # 패턴 = 텍스트
        ("ab", "abc", []),                        # 패턴이 더 김
        ("", "a", []),                            # 빈 텍스트
        ("abcabcabc", "c", [2, 5, 8]),            # 한 글자 패턴
        ("xyz", "a", []),                         # 패턴 글자가 텍스트에 없음
        ("GCATCGCAGAGAGTATACAGTACG", "GCAGAGAG", [5]),
    ]

    def test_known(self):
        for text, pattern, want in self.CASES:
            for name, fn in search.ALGORITHMS.items():
                with self.subTest(algo=name, text=text, pattern=pattern):
                    self.assertEqual(fn(text, pattern), want)

    def test_empty_pattern(self):
        for fn in search.ALGORITHMS.values():
            with self.assertRaises(ValueError):
                fn("abc", "")


class TestRandom(unittest.TestCase):
    def test_random(self):
        # 작은 알파벳 랜덤 3000쌍. 절반은 텍스트에서 잘라 낸 패턴
        rng = random.Random(7)
        for trial in range(3000):
            alphabet = rng.choice(["ab", "abc", "ACGT", "abcdefghij"])
            n = rng.randint(0, 60)
            m = rng.randint(1, 8)
            text = "".join(rng.choice(alphabet) for _ in range(n))
            if text and rng.random() < 0.5:
                p = rng.randrange(max(n - m + 1, 1))
                pattern = text[p:p + m] or "a"
            else:
                pattern = "".join(rng.choice(alphabet) for _ in range(m))
            want = reference(text, pattern)
            for name, fn in search.ALGORITHMS.items():
                self.assertEqual(fn(text, pattern), want, (trial, name, text, pattern))


class TestKMP(unittest.TestCase):
    def test_failure(self):
        self.assertEqual(search.kmp_failure("ABABC"), [0, 0, 1, 2, 0])
        self.assertEqual(search.kmp_failure("aabaaab"), [0, 1, 0, 1, 2, 2, 3])


class TestBoyerMoore(unittest.TestCase):
    def test_bad_char_table(self):
        self.assertEqual(search.bm_bad_char("ABABC"), {"A": 2, "B": 3, "C": 4})


class TestRabinKarp(unittest.TestCase):
    def test_tiny_modulus(self):
        # q가 작아서 가짜 일치가 많아도 답은 맞아야 함
        rng = random.Random(11)
        for _ in range(500):
            text = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 50)))
            pattern = "".join(rng.choice("abcd") for _ in range(rng.randint(1, 5)))
            for mod in (3, 7, 31):
                self.assertEqual(search.rabin_karp(text, pattern, mod=mod), reference(text, pattern))


if __name__ == "__main__":
    unittest.main()
