"""Direct window checks and an exhaustive small-instance converse."""
import unittest
from collections import Counter
from functools import lru_cache
from itertools import combinations, product

from asdn.pooled_message import (AnyStopLayout, ContinuingLayout, Layout,
                                 PlannedLayout, TerminalLayout, answer_splits,
                                 inverse_step, stop_message)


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


class OptimalTransitions(unittest.TestCase):
    def test_all_pairs_of_tables_against_decision_trees(self):
        # Two reads, three groups. A six-bit history uses two bits per group.
        # A constant answer means equality outside the control, whose two
        # answers are fixed. Allow reads of the control too.
        def readable(hist, control, left):
            mask = 63 ^ (3 << (2 * control))
            if len({h & mask for h in hist}) == 1:
                return True
            if left == 0:
                return False
            for bit in (1, 2, 4, 8, 16, 32):
                a = [h for h in hist if h & bit]
                b = [h for h in hist if not h & bit]
                if a and b and readable(a, control, left-1) and readable(b, control, left-1):
                    return True
            return False

        @lru_cache(None)
        def cost(old):
            # Minimum number of terminal names for this old class. Enumerate
            # all subsets of new values and all partitions into valid subsets.
            valid = []
            best = [0] + [9] * 15
            for subset in range(1, 16):
                hist = [4*x + y for x in old for y in range(4) if subset & (1 << y)]
                if all(readable(hist, c, 2) for c in range(3)):
                    valid.append(subset)
                for group in valid:
                    if group & subset == group:
                        best[subset] = min(best[subset], 1 + best[subset ^ group])
            self.assertLessEqual(best[15], 4)
            return best[15]

        def accepted(t, rows):
            try:
                inverse_step(t, 2, rows)
                return True
            except ValueError:
                return False

        first = list(product(range(2), repeat=4))
        second = list(product(range(4), repeat=8))
        rows = [b for b in second if accepted(2, (b[:4], b[4:]))]
        self.assertEqual(len(rows), 3**2 * 24)
        predicted = {(a, b) for b in rows for a in first if accepted(1, (a,))}
        counts = Counter()
        feasible = set()
        for a in first:
            inputs = [4*i + j for i in a for j in range(4)]
            for b in second:
                cells = [[], [], [], []]
                for h, i in enumerate(inputs):
                    cells[b[i]].append(h)
                # Last group as control requires all old histories in a
                # cell to fit four leaves. Thus each of four cells has
                # size four and different cells cannot share a final name.
                if all(len(cell) == 4 for cell in cells):
                    needed = sum(cost(tuple(cell)) for cell in cells)
                    counts[needed] += 1
                    if needed <= 8:
                        feasible.add((a, b))
        self.assertEqual(counts, {8: 1296, 12: 10368, 16: 20352})
        self.assertEqual(len(feasible), 1296)
        self.assertEqual(feasible, predicted)

    def test_invalid_transitions(self):
        for bad in (((0, 0, 0, 1), (2, 2, 3, 3)), ((0, 0, 1, 1), (1, 1, 2, 2))):
            with self.assertRaises(ValueError):
                inverse_step(2, 2, bad)
        with self.assertRaises(ValueError):
            inverse_step(3, 2, [range(4)] * 4)

    def check_stops(self, r, depth, splits):
        tables, inverses = [], []
        parents = 1
        for t in range(1, depth + 1):
            # Reverse the numerical IDs at every step.
            if t <= r:
                table = [tuple(2*parents - 1 - 2*p - bit for bit in next(splits))
                         for p in range(parents)]
            else:
                table = [tuple(4*parents - 1 - 4*p - i for i in range(4))
                         for p in range(parents)]
            tables.append(table)
            inverses.append(inverse_step(t, r, table))
            parents = len(inverses[-1])
            for world in histories(t, 2):
                state = 0
                for step, (a, b) in zip(tables, world):
                    state = step[state][2*(a == 5) + (b == 5)]
                msg = stop_message(inverses, r, state)
                self.assertEqual(len(msg), Layout(t, 2, r).bits)
                for control in range(t):
                    seen = set()

                    def lookup(g, j):
                        self.assertNotEqual(g, control)
                        self.assertNotIn((g, j), seen)
                        seen.add((g, j))
                        return int(world[g][j] == 5)

                    self.assertEqual(answer_splits(tables, r, msg, control, lookup),
                                     answers(world, control))
                    self.assertLessEqual(len(seen), r)

    def test_all_causal_splits(self):
        parts = ((0, 0, 1, 1), (0, 1, 0, 1), (0, 1, 1, 0))
        for tree in product(parts, repeat=3):
            self.check_stops(2, 4, iter(tree))
        # Four groups with four reads retain only three labels on stopping.
        self.check_stops(4, 6, iter(parts * 5))


class OptimalClasses(unittest.TestCase):
    def test_all_maximum_classes_at_three_groups(self):
        # Each two-group projection has at most four values. Enumerate
        # arbitrary subsets, pruning only when that limit would be exceeded.
        space = tuple(product(range(4), repeat=3))

        def search(prefix, pool, xy, xz, yz):
            possible = [(a, b, c) for a, b, c in pool
                        if (len(xy) < 4 or (a, b) in xy)
                        and (len(xz) < 4 or (a, c) in xz)
                        and (len(yz) < 4 or (b, c) in yz)]
            if len(prefix) == 8:
                self.assertFalse(possible)
                yield prefix
                return
            for i, (a, b, c) in enumerate(possible):
                if len(prefix) + len(possible) - i < 8:
                    break
                yield from search(prefix + ((a, b, c),), possible[i+1:],
                                  xy | {(a, b)}, xz | {(a, c)}, yz | {(b, c)})

        # Translate any nonempty subset to include the origin. Coordinate
        # relabeling preserves all projection sizes.
        root = {(0, 0)}
        rooted = list(search((space[0],), space[1:], root, root, root))
        self.assertEqual(len(rooted), 27)
        classes = {frozenset((a ^ i, b ^ j, c ^ k) for a, b, c in cell)
                   for cell in rooted for i, j, k in space}
        self.assertEqual(len(classes), 216)
        for cell in classes:
            factors = [set(column) for column in zip(*cell)]
            self.assertEqual(list(map(len, factors)), [2, 2, 2])
            self.assertEqual(cell, set(product(*factors)))
            for t in (1, 2):
                self.assertEqual(len({x[:t] for x in cell}), 2**t)

    def test_no_fixed_second_group_predicate_is_required(self):
        # The first saved bit selects which member of group two to keep.
        cells = {}
        for x in product(range(4), repeat=3):
            bits = tuple(divmod(v, 2) for v in x)
            a = bits[0][0]
            message = (a, bits[1][a], bits[2][0])
            cells.setdefault(message, set()).add(x[1])
            world = tuple(tuple(5 if d else 12 for d in group) for group in bits)
            for control in range(3):
                result = []
                reads = 0
                for i, saved_index in enumerate((0, message[0], 0)):
                    if i == control:
                        result.append((1, 1))
                        continue
                    other = bits[i][1-saved_index]
                    reads += 1
                    pair = (1-message[i], 1-other)
                    result.append(pair[::-1] if saved_index else pair)
                self.assertEqual(reads, 2)
                self.assertEqual(tuple(result), answers(world, control))
        self.assertEqual(len(cells), 8)
        # Each of the 14 nonconstant Boolean functions varies in some cell.
        for mask in range(1, 15):
            self.assertTrue(any(len({(mask >> x) & 1 for x in values}) == 2
                                for values in cells.values()))


class AnyStopMessage(unittest.TestCase):
    def test_all_stops_from_one_stream(self):
        for world in histories(5, 2):
            drops = [tuple(int(x == 5) for x in pair) for pair in world]
            expected = [[answers(world[:t], c) for c in range(t)] for t in range(1, 6)]
            for r in range(12):
                previous = ()
                for t, pair in enumerate(drops, 1):
                    # Branch before deciding whether this group ends the stream.
                    terminal = AnyStopLayout(t, 2, r, final=True)
                    message = terminal.receive(previous, pair)
                    ongoing = AnyStopLayout(t, 2, r).receive(previous, pair)
                    self.assertEqual(len(message), Layout(t, 2, r).bits)
                    self.assertEqual(message, ongoing[:len(message)])
                    for c in range(t):
                        seen = set()

                        def lookup(g, j):
                            self.assertTrue(0 <= g < t and g != c)
                            self.assertNotIn((g, j), seen)
                            seen.add((g, j))
                            return drops[g][j]

                        self.assertEqual(terminal.answer(message, c, lookup), expected[t-1][c])
                        self.assertLessEqual(len(seen), r)
                    previous = ongoing

    def test_match_both_lower_bounds_and_peak(self):
        for r in range(101):
            extra = []
            for t in range(1, r+12):
                base = ContinuingLayout(t, 2, r).bits
                lower = base
                if r >= 2 and t <= r:
                    lower = max(base, PlannedLayout(t, 2, r, r+1).bits)
                plan = AnyStopLayout(t, 2, r)
                self.assertEqual(plan.bits, lower)
                extra.append(plan.bits - base)
            self.assertEqual(max(extra), r//2)

    def test_invalid_stream_input(self):
        for args in ((1, 1, 5, False), (2, 2, 2, 1)):
            with self.assertRaises(ValueError):
                AnyStopLayout(*args)
        plan = AnyStopLayout(3, 2, 2, final=True)
        for old, pair in (((), (0, 0)), ((0, 0), (1,)), ((0, 1), (2, 0))):
            with self.assertRaises(ValueError):
                plan.receive(old, pair)


class PlannedMessage(unittest.TestCase):
    def test_all_histories_early_stops_and_restarts(self):
        for n in range(3, 6):
            for r in range(n-1, 2*n-3):
                for world in histories(n, 2):
                    drops = tuple(tuple(int(x == 5) for x in group) for group in world)
                    plan = PlannedLayout(1, 2, r, n)
                    msg = plan.encode(lambda g, j: drops[g][j])
                    for t in range(1, n+1):
                        if t > 1:
                            msg = plan.append(msg, drops[t-1])
                            plan = PlannedLayout(t, 2, r, n)
                        self.assertEqual(len(msg), plan.bits)
                        for c in range(t):
                            seen = set()

                            def read(g, j):
                                self.assertTrue(0 <= g < t and g != c)
                                self.assertNotIn((g, j), seen)
                                seen.add((g, j))
                                return drops[g][j]

                            self.assertEqual(plan.answer(msg, c, read), answers(world[:t], c))
                            self.assertLessEqual(len(seen), r)

    def test_coordinate_optima_by_enumeration(self):
        # Enumerate how many bits each group contributes, with no preference
        # for a particular arrival order. The proof also covers nonlinear codes.
        for n in range(3, 9):
            for r in range(n-1, 2*n-3):
                size = Layout(n, 2, r).bits
                feasible = []
                for allocation in product(range(3), repeat=n):
                    if sum(allocation) != size:
                        continue
                    if all(sum(2-a for g, a in enumerate(allocation) if g != c) <= r
                           for c in range(n)):
                        feasible.append(allocation)
                for t in range(1, n+1):
                    least = min(sum(a[:t]) for a in feasible)
                    self.assertEqual(PlannedLayout(t, 2, r, n).bits, least)

    def test_peak_extra_storage(self):
        for n in range(3, 51):
            for r in range(n-1, 2*n-3):
                k = 2*(n-1)-r
                extra = [PlannedLayout(t, 2, r, n).bits - ContinuingLayout(t, 2, r).bits
                         for t in range(1, n)]
                self.assertEqual(max(extra), k//2)
                self.assertEqual(extra[-1], 0)
                self.assertEqual(PlannedLayout(n, 2, r, n).bits, Layout(n, 2, r).bits)
                self.assertEqual(TerminalLayout(n, 2, r).bits, k+2)

    def test_public_horizon_and_scope(self):
        for args in ((2, 1, 2, 3), (1, 2, 1, 3), (4, 2, 2, 3), (1, 2, 3, 3)):
            with self.assertRaises(ValueError):
                PlannedLayout(*args)
        with self.assertRaises(ValueError):
            PlannedLayout(3, 2, 2, 3).append((0, 1, 0), (1, 1))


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
