"""정답 테스트 (make test)

정답 = 모든 시작 위치 i에서 text.startswith(pattern, i)로 직접 확인한 결과
"""

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import counted  # noqa: E402
import inputs  # noqa: E402
import search  # noqa: E402

ALL = {**search.ALGORITHMS, **search.EXTRA}
ALL_COUNTED = {**counted.ALGORITHMS, **counted.EXTRA}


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
            for name, fn in ALL.items():
                with self.subTest(algo=name, text=text, pattern=pattern):
                    self.assertEqual(fn(text, pattern), want)
            for name, fn in ALL_COUNTED.items():
                with self.subTest(algo="counted " + name, text=text, pattern=pattern):
                    self.assertEqual(fn(text, pattern)[0], want)

    def test_empty_pattern(self):
        for fn in ALL.values():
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
            for name, fn in ALL.items():
                self.assertEqual(fn(text, pattern), want, (trial, name, text, pattern))
            for name, fn in ALL_COUNTED.items():
                self.assertEqual(fn(text, pattern)[0], want, (trial, "counted " + name, text, pattern))


class TestKMP(unittest.TestCase):
    def test_failure(self):
        self.assertEqual(search.kmp_failure("ABABC"), [0, 0, 1, 2, 0])
        self.assertEqual(search.kmp_failure("aabaaab"), [0, 1, 0, 1, 2, 2, 3])


class TestBoyerMoore(unittest.TestCase):
    def test_bad_char_table(self):
        self.assertEqual(search.bm_bad_char("ABABC"), {"A": 2, "B": 3, "C": 4})

    def test_good_suffix_full_match_is_period(self):
        # 다 맞았을 때 이동 거리 = 패턴의 가장 짧은 주기
        for pattern, period in [("abab", 2), ("aaaa", 1), ("abcab", 3), ("abc", 3)]:
            self.assertEqual(search.bm_good_suffix(pattern)[0], period)


class TestCounts(unittest.TestCase):
    # 비교 횟수가 이론이랑 맞는지
    def test_kmp_at_most_2n(self):
        rng = random.Random(3)
        for _ in range(300):
            text = "".join(rng.choice("ab") for _ in range(rng.randint(1, 200)))
            pattern = "".join(rng.choice("ab") for _ in range(rng.randint(1, 10)))
            self.assertLessEqual(counted.kmp(text, pattern)[1]["cmp"], 2 * len(text))

    def test_brute_force_worst_is_nm(self):
        n, m = 1000, 16
        _, st = counted.brute_force("a" * n, "a" * (m - 1) + "b")
        self.assertEqual(st["cmp"], (n - m + 1) * m)

    def test_trace(self):
        # 그림 1용 trace: 비교할 때마다 위치 하나 -> 길이 = 비교 횟수, 위치는 텍스트 안
        rng = random.Random(1208)
        for _ in range(300):
            t = "".join(rng.choice("ab") for _ in range(rng.randint(0, 40)))
            p = "".join(rng.choice("ab") for _ in range(rng.randint(1, 6)))
            for name, f in {**counted.ALGORITHMS, **counted.EXTRA}.items():
                tr = []
                out, c = f(t, p, trace=tr)
                self.assertEqual(len(tr), c["cmp"], name)
                self.assertTrue(all(0 <= x < len(t) for x in tr), name)
                self.assertEqual(out, f(t, p)[0], name)

    def test_real_dna(self):
        # 실제 DNA: 100만 글자, ACGT만, 앞 n글자
        for kind in inputs.REAL_DNA:
            text = inputs.text_for(kind, 1_000_000)
            self.assertEqual(len(text), 1_000_000)
            self.assertLessEqual(set(text), set("ACGT"))
            self.assertEqual(inputs.text_for(kind, 1000), text[:1000])

    def test_worst_inputs(self):
        # w1: 단순 비교 n·m, KMP 2n 이하, BM은 위치마다 1번
        # w3: 모든 위치가 답. 단순 비교와 BM(Galil 규칙 없음)은 n·m, KMP는 n
        n, m = 1000, 16
        text, pattern = inputs.worst_case("w1", n, m)
        self.assertEqual(counted.brute_force(text, pattern)[1]["cmp"], (n - m + 1) * m)
        self.assertLessEqual(counted.kmp(text, pattern)[1]["cmp"], 2 * n)
        self.assertEqual(counted.boyer_moore(text, pattern)[1]["cmp"], n - m + 1)
        text, pattern = inputs.worst_case("w3", n, m)
        self.assertEqual(counted.brute_force(text, pattern)[1]["cmp"], (n - m + 1) * m)
        self.assertEqual(counted.boyer_moore(text, pattern)[1]["cmp"], (n - m + 1) * m)
        self.assertEqual(counted.kmp(text, pattern)[1]["cmp"], n)
        for kind, answer in (("w1", []), ("w3", list(range(n - m + 1)))):
            text, pattern = inputs.worst_case(kind, n, m)
            for name, f in {**search.ALGORITHMS, **search.EXTRA}.items():
                self.assertEqual(f(text, pattern), answer, (kind, name))

    def test_midterm_example(self):
        text, pattern = "ABABDABACDABABCABAB", "ABABC"
        self.assertEqual(counted.brute_force(text, pattern)[1]["cmp"], 31)
        self.assertEqual(counted.kmp(text, pattern)[1]["cmp"], 23)


class TestInputs(unittest.TestCase):
    def test_reproducible(self):
        self.assertEqual(inputs.text_for("dna", 1000), inputs.text_for("dna", 1000))
        self.assertEqual(set(inputs.text_for("binary", 1000)), {"a", "b"})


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
