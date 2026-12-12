"""Check synthetic decision trees against joint masses in the two worlds."""
from fractions import Fraction as F
from functools import lru_cache
import json
import subprocess
import sys
import unittest

from asdn.frontier import detection_limit, frontier, report, upper_boundary


def branches(mass, action):
    # Explicit X and Y likelihoods in model order A, B, C.
    high = 2 if action == "X" else 1
    one = tuple(w*(3 if i == high else 1)/4 for i, w in enumerate(mass))
    return tuple(w-x for w, x in zip(mass, one)), one


PRIOR = (F(1, 3),)*3


def score(tree, left, mass=PRIOR, survival=F(1)):
    if left == 0:
        assert tree in ("A", "B", "C")
        return sum(mass)-mass["ABC".index(tree)], F(0)
    action, zero, one = tree
    if action == "Z":
        assert one == "hit"
        error, hits = score(zero, left-1, mass, survival*2/3)
        return error, hits + sum(mass)*survival/3
    assert action in ("X", "Y")
    a, b = branches(mass, action)
    e, d = score(zero, left-1, a, survival)
    f, g = score(one, left-1, b, survival)
    return e+f, d+g


def support(budget, slope):
    """Optimize detection minus slope times error without pruning any action."""
    @lru_cache(None)
    def value(left, mass, survival):
        if not left:
            return -slope*(sum(mass)-max(mass))
        options = [sum(mass)*survival/3 + value(left-1, mass, survival*2/3)]
        for action in ("X", "Y"):
            options.append(sum(value(left-1, child, survival)
                               for child in branches(mass, action)))
        return max(options)
    return value(budget, PRIOR, F(1))


class FrontierTests(unittest.TestCase):
    def test_all_witnesses_and_baselines(self):
        for n in range(9):
            rows = report(n, trees=True)
            for v in rows["vertices"]:
                self.assertEqual(score(v["tree"], n), (v["error"], v["detection"]))
            self.assertEqual(rows["vertices"][-1]["detection"], 1-F(2, 3)**n)
            for entry in rows["policies"].values():
                self.assertGreaterEqual(entry["detection_gap"], 0)

    def test_supporting_lines(self):
        for n in range(1, 7):
            vertices = list(frontier(n))
            for (x, y), (u, v) in zip(vertices, vertices[1:]):
                slope = (v-y)/(u-x)
                self.assertEqual(support(n, slope), y-slope*x)
            # Errors are multiples of 1/(3*4**n) and detection lies in [0,1].
            steep = 3*4**n + 1
            x, y = vertices[0]
            self.assertEqual(support(n, steep), y-steep*x)

    def test_six_trials(self):
        rows = report(6)
        self.assertEqual(len(rows["vertices"]), 12)
        self.assertNotIn("tree", rows["vertices"][0])
        self.assertEqual(rows["vertices"][0], dict(error=F(419, 2048),
                                                  detection=F(33185, 82944)))
        self.assertEqual({k: v["max_detection"] for k, v in rows["policies"].items()},
                         dict(cycle=F(5405, 6804), uniform=F(19970285, 25509168),
                              greedy=F(33185, 82944), guarded=F(2635, 3888)))

    def test_randomization_and_dominated_points(self):
        ends = ((F(0), F(0)), (F(1), F(1)))
        points = ends + ((F(1, 3), F(1, 3)), (F(1, 2), F(0)), (F(1), F(1, 2)))
        self.assertEqual(upper_boundary(points), ends)
        self.assertEqual(detection_limit(ends, F(1, 5)), F(1, 5))
        self.assertEqual(detection_limit(((F(1, 2), F(1, 4)),), F(1)), F(1, 4))
        with self.assertRaises(ValueError):
            detection_limit(tuple(frontier(2)), F(1, 4))
        for bad in (-1, True, 2.0, 9):
            with self.assertRaises(ValueError):
                frontier(bad)

    def test_two_trial_cli(self):
        result = subprocess.check_output([sys.executable, "-m", "asdn.frontier",
                                          "--budget", "2", "--trees"])
        data = json.loads(result)
        self.assertTrue(data["synthetic"])
        self.assertEqual(data["vertices"][0], {
            "error": "3/8", "detection": "5/36",
            "tree": ["X", ["Y", "A", "B"], ["Z", "C", "hit"]]})
