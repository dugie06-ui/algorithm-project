"""정답 테스트 (make test). 정답 = 모든 i에서 text.startswith(pattern, i)"""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import counted  # noqa: E402
import inputs  # noqa: E402
import search  # noqa: E402

ALL_TIMED = {**search.ALGORITHMS, **search.EXTRA}
ALL_COUNTED = {**counted.ALGORITHMS, **counted.EXTRA}


def reference(text, pattern):
    return [i for i in range(len(text) - len(pattern) + 1) if text.startswith(pattern, i)]


class TestKnownCases(unittest.TestCase):
    CASES = [
        ("ABABDABACDABABCABAB", "ABABC", [10]),   # 중간발표 예시
        ("aaaa", "aa", [0, 1, 2]),                # 겹치는 일치
        ("abc", "abc", [0]),                      # 패턴 = 텍스트
        ("ab", "abc", []),                        # 패턴이 더 길다
        ("", "a", []),                            # 빈 텍스트
        ("abcabcabc", "c", [2, 5, 8]),            # 한 글자 패턴
        ("abababab", "abab", [0, 2, 4]),
        ("xyz", "a", []),                         # 패턴 글자가 텍스트에 없다
        ("GCATCGCAGAGAGTATACAGTACG", "GCAGAGAG", [5]),
        ("here is a simple example", "example", [17]),
    ]

    def test_timed_versions(self):
        for text, pattern, want in self.CASES:
            for name, fn in ALL_TIMED.items():
                with self.subTest(algo=name, text=text, pattern=pattern):
                    self.assertEqual(fn(text, pattern), want)

    def test_counted_versions(self):
        for text, pattern, want in self.CASES:
            for name, fn in ALL_COUNTED.items():
                with self.subTest(algo=name, text=text, pattern=pattern):
                    self.assertEqual(fn(text, pattern)[0], want)

    def test_empty_pattern_rejected(self):
        for name, fn in ALL_TIMED.items():
            with self.subTest(algo=name):
                with self.assertRaises(ValueError):
                    fn("abc", "")


class TestRandom(unittest.TestCase):
    # 랜덤 3000쌍

    def test_random_small_alphabets(self):
        rng = random.Random(7)
        for trial in range(3000):
            alphabet = rng.choice(["ab", "abc", "ACGT", "abcdefghij"])
            n = rng.randint(0, 60)
            m = rng.randint(1, 8)
            text = "".join(rng.choice(alphabet) for _ in range(n))
            if text and rng.random() < 0.5:   # 절반은 텍스트에서 잘라 낸 패턴
                p = rng.randrange(max(n - m + 1, 1))
                pattern = text[p:p + m] or "a"
            else:
                pattern = "".join(rng.choice(alphabet) for _ in range(m))
            want = reference(text, pattern)
            for name, fn in ALL_TIMED.items():
                self.assertEqual(fn(text, pattern), want, (trial, name, text, pattern))
            for name, fn in ALL_COUNTED.items():
                self.assertEqual(fn(text, pattern)[0], want, (trial, name, text, pattern))

    def test_rabin_karp_tiny_modulus(self):
        # q가 작아서 가짜 일치가 많아도 답은 맞아야 함
        rng = random.Random(11)
        for _ in range(500):
            text = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 50)))
            pattern = "".join(rng.choice("abcd") for _ in range(rng.randint(1, 5)))
            for mod in (3, 7, 31):
                self.assertEqual(search.rabin_karp(text, pattern, mod=mod), reference(text, pattern))
                self.assertEqual(counted.rabin_karp(text, pattern, mod=mod)[0], reference(text, pattern))


class TestTheory(unittest.TestCase):
    # 비교 횟수가 이론이랑 맞는지

    def test_kmp_at_most_2n(self):
        rng = random.Random(3)
        for _ in range(300):
            text = "".join(rng.choice("ab") for _ in range(rng.randint(1, 200)))
            pattern = "".join(rng.choice("ab") for _ in range(rng.randint(1, 10)))
            _, st = counted.kmp(text, pattern)
            self.assertLessEqual(st["cmp"], 2 * len(text))

    def test_kmp_one_char_compared_m_times(self):
        # w3: c 하나를 m번 비교, 그래도 전체는 2n 이하
        for m in (4, 16, 64):
            text, pattern = inputs.worst_case("w3", 10 * m, m)
            _, st = counted.kmp(text, pattern)
            self.assertEqual(st["max_per_char"], m)
            self.assertLessEqual(st["cmp"], 2 * len(text))

    def test_brute_force_worst_is_nm(self):
        n, m = 1000, 16
        text, pattern = inputs.worst_case("w1", n, m)
        _, st = counted.brute_force(text, pattern)
        self.assertEqual(st["cmp"], (n - m + 1) * m)

    def test_boyer_moore_w1_is_linear(self):
        # w1에서 BM은 위치마다 1번
        n, m = 1000, 16
        text, pattern = inputs.worst_case("w1", n, m)
        _, st = counted.boyer_moore(text, pattern)
        self.assertEqual(st["cmp"], n - m + 1)

    def test_boyer_moore_w2_quadratic_galil_linear(self):
        n, m = 1000, 16
        text, pattern = inputs.worst_case("w2", n, m)
        _, basic = counted.boyer_moore(text, pattern)
        _, galil = counted.boyer_moore_galil(text, pattern)
        self.assertEqual(basic["cmp"], (n - m + 1) * m)
        self.assertEqual(galil["cmp"], m + (n - m))

    def test_good_suffix_full_match_shift_is_period(self):
        for pattern, period in [("abab", 2), ("aaaa", 1), ("abcab", 3), ("abc", 3)]:
            self.assertEqual(search.bm_good_suffix(pattern)[0], period)

    def test_kmp_failure_known(self):
        self.assertEqual(search.kmp_failure("ABABC"), [0, 0, 1, 2, 0])
        self.assertEqual(search.kmp_failure("aabaaab"), [0, 1, 0, 1, 2, 2, 3])


class TestInputs(unittest.TestCase):
    def test_reproducible(self):
        self.assertEqual(inputs.text_for("dna", 1000), inputs.text_for("dna", 1000))
        self.assertEqual(set(inputs.text_for("binary", 1000)), {"a", "b"})

    def test_patterns_occur(self):
        text = inputs.text_for("english", 10_000)
        for p in inputs.patterns_for(text, 16, 5):
            self.assertIn(p, text)


if __name__ == "__main__":
    unittest.main()
