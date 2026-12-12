"""Independent checks of the synthetic policy benchmark."""
from fractions import Fraction as F
from itertools import product
from math import comb, prod
import unittest

from asdn.compare import compare, evaluate


class PolicyTests(unittest.TestCase):
    def test_zero_budget(self):
        for scores in compare(0).values():
            self.assertEqual(scores, {"error": F(2, 3), "detection": 0})

    def test_shift_detection_probabilities(self):
        for n in (1, 2, 3, 6):
            scores = compare(n)
            self.assertEqual(scores["greedy"]["detection"], 0)
            self.assertEqual(scores["uniform"]["detection"], 1 - F(8, 9)**n)
            for policy in ("cycle", "guarded"):
                self.assertEqual(scores[policy]["detection"], 1 - F(2, 3)**(n//3))

    def test_cycle_against_joint_likelihoods(self):
        # Six trials X Y Z X Y Z. Z is deterministic in the reference family.
        # Sum the joint probability of the most likely model at each leaf.
        correct = F(0)
        for bits in product((0, 1), repeat=4):
            likelihoods = []
            for pattern in ((0, 0), (0, 1), (1, 0)):
                likelihoods.append(prod(F(3 if bit == signal else 1, 4)
                                        for bit, signal in zip(bits, pattern*2)))
            correct += max(likelihoods)/3
        self.assertEqual(evaluate("cycle", 6)["error"], 1-correct)

    def test_forced_observations_reduce_discrimination_budget(self):
        self.assertEqual(evaluate("guarded", 6)["error"], evaluate("greedy", 4)["error"])
        self.assertGreater(evaluate("guarded", 6)["error"], evaluate("greedy", 6)["error"])

    def test_uniform_against_multinomial_counts(self):
        # Count X and Y visits, then successes of each type without updating
        # a posterior. Remaining trials are visits to Z with outcome zero.
        n = 6
        correct = F(0)
        for x in range(n + 1):
            for y in range(n - x + 1):
                paths = comb(n, x)*comb(n-x, y)
                for i, j in product(range(x+1), range(y+1)):
                    best = max(3**(x-i+y-j), 3**(x-i+j), 3**(i+y-j))
                    correct += F(paths*comb(x, i)*comb(y, j)*best, 3**(n+1)*4**(x+y))
        self.assertEqual(evaluate("uniform", n)["error"], 1-correct)

    def test_documented_six_trial_results(self):
        self.assertEqual(compare(6), {
            "cycle": {"error": F(11, 32), "detection": F(5, 9)},
            "uniform": {"error": F(93391, 279936), "detection": F(269297, 531441)},
            "greedy": {"error": F(419, 2048), "detection": 0},
            "guarded": {"error": F(35, 128), "detection": F(5, 9)},
        })

    def test_invalid_policy_or_budget(self):
        with self.assertRaises(ValueError):
            evaluate("other", 1)
        for n in (True, -1, 2.0, 13):
            with self.assertRaises(ValueError):
                evaluate("cycle", n)
