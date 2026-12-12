from fractions import Fraction as F
import unittest

from asdn.demo import Experiment, demo, plan, update


class ModelTests(unittest.TestCase):
    def test_adaptive_choice(self):
        result = demo()
        self.assertTrue(result["synthetic"])
        first, second = result["rounds"]
        self.assertEqual([first["experiment"], second["experiment"]], ["X", "Y"])
        self.assertEqual(first["variance_per_cost"], "1/18")
        self.assertEqual(first["posterior"], ["3/7", "3/7", "1/7"])
        self.assertEqual(second["prior"], first["posterior"])
        self.assertEqual(second["posterior"], ["3/13", "9/13", "1/13"])

    def test_no_differentiating_prediction(self):
        self.assertIsNone(plan([F(1, 2)]*2, [Experiment("shared", 1, (0, 0))]))
        self.assertIsNone(plan([1, 0], [Experiment("unused", 1, (0, 1))]))

    def test_cost_and_frozen_predictions(self):
        values = [0, F(1, 2)]
        selected = plan([F(1, 2)]*2, [Experiment("expensive", 5, (0, 1)),
                                      Experiment("cheap", 1, values)])
        self.assertEqual(selected.experiment.name, "cheap")
        values[0] = 1
        self.assertEqual(update(selected, 1), (0, 1))

    def test_impossible_observation(self):
        # A frozen plan can also represent a forced, exploratory measurement.
        from asdn.demo import Plan
        frozen = Plan(Experiment("shared", 1, (F(0), F(0))), (F(1, 2),)*2, F(0))
        for observation in (1, True, -1):
            with self.assertRaises(ValueError):
                update(frozen, observation)

    def test_invalid_menu(self):
        for option in (Experiment("bad", 0, (0, 1)), Experiment("bad", 1, (0, 2)),
                       Experiment("bad", 1, (0,))):
            with self.assertRaises(ValueError):
                plan([F(1, 2)]*2, [option])
