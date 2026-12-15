"""Direct window checks and an exhaustive small-instance converse."""
import unittest
from itertools import combinations, product

from asdn.pooled_message import ContinuingLayout, Layout, TerminalLayout


def histories(n, width):
    options = ((5, 12), (12, 5)) if width == 1 else tuple(product((5, 12), repeat=2))
    return product(options, repeat=n)


def spectrum(x):
    return (5, 10, x, 2*x, 27, 54, 54, 108)


def passes(x, second):
    start = 2 if second else 0
    window = spectrum(x)[start:start+6]
    falling = False
    for a, b in zip(window, window[1:]):
        if falling and b > a:
            return 0
        falling |= b < a
    return 1


def answers(world, control):
    return tuple(tuple(passes(x, i == control) for x in pair)
                 for i, pair in enumerate(world))


class TerminalMessage(unittest.TestCase):
    def test_every_stop_through_four_groups(self):
        for width in (1, 2):
            for n in range(1, 5):
                for world in histories(n, width):
                    drops = [tuple(int(x == 5) for x in group) for group in world]
                    expected = [answers(world, c) for c in range(n)]
                    for r in range(n*width + 2):
                        old = ()
                        if n > 1:
                            old = ContinuingLayout(1, width, r).encode(
                                lambda g, j: drops[g][j])
                            for i in range(1, n-1):
                                old = ContinuingLayout(i, width, r).append(old, drops[i])
                        end = TerminalLayout(n, width, r)
                        message = end.close(old, drops[-1])
                        self.assertEqual(len(message), end.bits)
                        for control in range(n):
                            seen = set()

                            def read(g, j):
                                self.assertNotIn((g, j), seen)
                                self.assertNotEqual(g, control)
                                seen.add((g, j))
                                return drops[g][j]

                            self.assertEqual(end.answer(message, control, read),
                                             expected[control])
                            self.assertLessEqual(len(seen), r)

    def test_gap_from_fresh_encoding(self):
        for width in (1, 2):
            for n in range(2, 101):
                for r in range(n*width+2):
                    end = TerminalLayout(n, width, r)
                    gap = end.bits - Layout(n, width, r).bits
                    self.assertEqual(gap, int(width == 2 and n-1 <= r <= 2*n-4))
                    self.assertLessEqual(end.bits, ContinuingLayout(n, width, r).bits)

    def test_final_classes_with_empty_earlier_prefix(self):
        # Three groups, width two. The first state is empty for r >= 2.
        # Enumerate all nonempty subsets of the 16 ordered suffix pairs.
        # Each subset sent to one message includes every first group.
        suffixes = list(histories(2, 2))
        sizes = {r: 0 for r in (2, 3, 4)}
        for count in range(1, 17):
            for subset in combinations(suffixes, count):
                required = 4 * max(len({pair[j] for pair in subset}) for j in (0, 1))
                for r in sizes:
                    if required <= 2**r:
                        sizes[r] = count
        self.assertEqual(sizes, {2: 1, 3: 4, 4: 16})
        for r, largest in sizes.items():
            self.assertEqual(largest * 2**TerminalLayout(3, 2, r).bits, 16)

    def test_invalid_closures(self):
        end = TerminalLayout(3, 1, 1)
        for old, new in (((), (1, 0)), ((0,), (1, 1)), ((2,), (0, 1))):
            with self.assertRaises(ValueError):
                end.close(old, new)


class ContinuingMessage(unittest.TestCase):
    def test_terminal_sender_cannot_recreate_a_fresh_encoding(self):
        # A zero-bit first prefix forces every subsequent updater to treat
        # the four possible initial groups alike for each fixed suffix.
        first = list(histories(1, 2))
        suffixes = list(histories(2, 2))
        self.assertEqual([ContinuingLayout(n, 2, 2).bits for n in (1, 2, 3)],
                         [0, 2, 4])
        self.assertEqual(Layout(3, 2, 2).bits, 3)
        self.assertEqual(len(suffixes), 16)
        for left, right in combinations(suffixes, 2):
            largest = max(len({answers(prefix + suffix, c)
                               for prefix in first for suffix in (left, right)})
                          for c in (1, 2))
            self.assertEqual(largest, 8)
        for world in histories(3, 2):
            def drop(g, j):
                return int(world[g][j] == 5)

            self.check_stream(world, 2, 2)
            static = Layout(3, 2, 2)
            message = static.encode(drop)
            for c in range(3):
                seen = []

                def lookup(g, j):
                    seen.append((g, j))
                    return drop(g, j)

                self.assertEqual(static.answer(message, c, lookup), answers(world, c))
                self.assertEqual(len(seen), 2)

    def test_six_to_seven_collision(self):
        # Fix the same seventh group for everyone and make it the control.
        # Count distinct required outputs without using the layout formula.
        for width, static, continuing, terminal in ((1, 0, 1, 2), (2, 6, 7, 9)):
            outputs = {answers(w + ((5, 12),), 6) for w in histories(6, width)}
            self.assertEqual(len(outputs), 1 << (6*width))
            self.assertEqual(Layout(6, width, 5).bits, static)
            self.assertEqual(ContinuingLayout(6, width, 5).bits, continuing)
            self.assertEqual(Layout(7, width, 5).bits, terminal)
            self.assertEqual(ContinuingLayout(7, width, 5).bits, terminal)
            self.assertEqual(len(outputs), 2 * (1 << static) * (1 << 5))
            self.assertEqual(len(outputs), (1 << continuing) * (1 << 5))

    def check_stream(self, world, width, r):
        def drop(g, j):
            values = spectrum(world[g][j])
            return int(values[1] > values[2])

        plan = ContinuingLayout(1, width, r)
        message = plan.encode(drop)
        for n in range(1, len(world)+1):
            if n > 1:
                new_group = (drop(n-1, 0), drop(n-1, 1))
                message = plan.append(message, new_group)
                # Only the message and public parameters survive the handoff.
                plan = ContinuingLayout(n, width, r)
            self.assertEqual(message, plan.encode(drop))
            self.assertEqual(len(message), plan.bits)
            for control in range(n):
                seen = set()

                def lookup(g, j):
                    self.assertTrue(0 <= g < n and g != control)
                    self.assertNotIn((g, j), seen)
                    seen.add((g, j))
                    return drop(g, j)

                self.assertEqual(plan.answer(message, control, lookup),
                                 answers(world[:n], control))
                self.assertLessEqual(len(seen), r)

    def test_all_prefixes(self):
        for width in (1, 2):
            for world in histories(4, width):
                for r in range(4*width+2):
                    self.check_stream(world, width, r)

    def test_seventh_group_every_history(self):
        for width in (1, 2):
            for world in histories(7, width):
                self.check_stream(world, width, 5)

    def test_premium_and_invalid_updates(self):
        for width in (1, 2):
            for n in range(2, 31):
                for r in range(n*width+2):
                    extra = ContinuingLayout(n, width, r).bits - Layout(n, width, r).bits
                    self.assertTrue(0 <= extra <= width)
                    self.assertEqual(extra == width, r == width*(n-1))
        start = ContinuingLayout(1, 1, 1)
        for old, new in (((), (1, 1)), ((), (1,)), ((), (2, 0)), ((0,), (1, 0))):
            with self.assertRaises(ValueError):
                start.append(old, new)


class PooledMessage(unittest.TestCase):
    def test_six_groups(self):
        # Each column gives a minimum message length for a late read cap.
        for width, costs in ((1, [6, 5, 4, 3, 2, 0]),
                             (2, [12, 11, 10, 9, 8, 6, 5, 4, 3, 2, 0])):
            self.assertEqual([Layout(6, width, r).bits for r in range(len(costs))],
                             costs)
            self.assertEqual(Layout(6, width, 100).bits, 0)

    def test_all_six_group_inputs_and_caps(self):
        for width in (1, 2):
            layouts = [Layout(6, width, r) for r in range(5*width + 1)]
            worst = [0] * len(layouts)
            cases = 0
            for world in histories(6, width):
                def drop(g, j):
                    values = spectrum(world[g][j])
                    return int(values[1] > values[2])

                truth = [answers(world, c) for c in range(6)]
                for layout in layouts:
                    message = layout.encode(drop)
                    self.assertEqual(len(message), layout.bits)
                    for control in range(6):
                        seen = set()

                        def lookup(g, j):
                            self.assertNotEqual(g, control)
                            self.assertNotIn((g, j), seen)
                            seen.add((g, j))
                            return drop(g, j)

                        self.assertEqual(layout.answer(message, control, lookup),
                                         truth[control])
                        self.assertLessEqual(len(seen), layout.reads)
                        worst[layout.reads] = max(worst[layout.reads], len(seen))
                        cases += 1
            self.assertEqual(worst, list(range(len(layouts))))
            self.assertEqual(cases, 2304 if width == 1 else 270336)

    def test_all_possible_message_classes(self):
        # An arbitrary nonlinear encoder may assign any subset to one message.
        # Even unrestricted binary replies can separate at most 2**r outputs.
        for n, width in ((2, 2), (3, 1), (4, 1)):
            worlds = list(histories(n, width))
            columns = [[answers(w, c) for w in worlds] for c in range(n)]
            largest = [0] * (width*(n-1) + 1)
            for size in range(1, len(worlds)+1):
                for subset in combinations(range(len(worlds)), size):
                    count = max(len({col[i] for i in subset}) for col in columns)
                    depth = (count - 1).bit_length()
                    largest[depth] = size
            for r in range(len(largest)):
                cells = max(largest[:r+1])
                # One fewer bit cannot cover the histories, even allowing
                # overlaps and every class having the largest feasible size.
                messages = (len(worlds) + cells - 1) // cells
                self.assertEqual((messages - 1).bit_length(), Layout(n, width, r).bits)

    def test_edge_cases(self):
        for args in ((0, 1, 0), (2, 3, 0), (2, 1, -1), (2, 1, True)):
            with self.assertRaises(ValueError):
                Layout(*args)
        for width in (1, 2):
            only = Layout(1, width, 0)
            self.assertEqual(only.encode(None), ())
            self.assertEqual(only.answer((), 0, None), ((1, 1),))
        layout = Layout(2, 1, 1)
        for message, control in (((1,), 0), ((), 2), ((), -1)):
            with self.assertRaises(ValueError):
                layout.answer(message, control, None)
        with self.assertRaises(ValueError):
            layout.answer((), 0, lambda g, j: 2)
