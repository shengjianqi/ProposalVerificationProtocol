"""Direct window checks and an exhaustive small-instance converse."""
import unittest
from collections import Counter
from functools import lru_cache
from itertools import combinations, product

from asdn.pooled_message import (AnyStopLayout, ContinuingLayout, Layout,
                                 PlannedLayout, TerminalLayout, answer_splits,
                                 forgetful_policy, inverse_step, read_missing,
                                 retention_examples, retention_panel,
                                 score_controls, stop_message)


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


class ShortMessage(unittest.TestCase):
    def test_two_bit_ceiling(self):
        shapes = [s for s in product(range(5), repeat=4)
                  if sum(s) == 4 and s == tuple(sorted(s, reverse=True))]
        self.assertEqual(len(shapes), 5)
        pairs = [{(i, j) for i, size in enumerate(s) for j in range(size)}
                 for s in shapes]

        def bounds(a, b, c):
            counts = Counter(((x, y) in a) + ((x, z) in b) + ((y, z) in c)
                             for x, y, z in product(range(4), repeat=3))
            return counts[2] + 2*counts[3], counts[3], counts[2] + 3*counts[3]

        columns = zip(*(bounds(*sets) for sets in product(pairs, repeat=3)))
        ceiling, joint, combined = map(max, columns)
        self.assertEqual((ceiling, joint, combined), (20, 8, 24))
        successes = [0, 0, 0]
        for world in histories(3, 2):
            msg = tuple(int(x == 5) for x in world[0])
            for control in range(3):
                read = 2 if control == 1 else 1
                drops = tuple(int(x == 5) for x in world[read])
                result = [(1, 1)] * 3
                if control != 0:
                    result[0] = tuple(1-d for d in msg)
                result[read] = tuple(1-d for d in drops)
                successes[control] += tuple(result) == answers(world, control)
        self.assertEqual(successes, [16, 64, 64])
        self.assertEqual(sum(successes), 64 + 4 * ceiling)

    def test_bounds_without_compression(self):
        # Independently permute y and z, retaining arbitrary x-neighbour sets.
        # Given A12 and A13 the best four entries of A23 are the four
        # largest additive gains, computed separately for each objective.
        columns = {tuple(sorted(sum(1 << (i//4) for i in edges if i%4 == j)
                                for j in range(4)))
                   for edges in combinations(range(16), 4)}
        self.assertEqual(len(columns), 133)

        def top_four(values):
            return sum(sorted(values)[-4:])

        # All neighbourhoods are four-bit masks, including on Python 3.9.
        sizes = tuple(bin(mask).count("1") for mask in range(16))

        def optimal(a, b):
            both = [sizes[u & v] for u in a for v in b]
            either = [sizes[u | v] for u in a for v in b]
            total = [s+t for s, t in zip(both, either)]
            return sum(both)+top_four(either), top_four(both), sum(both)+top_four(total)

        bounds = zip(*(optimal(a, b) for a, b in product(columns, repeat=2)))
        self.assertEqual(tuple(map(max, bounds)), (20, 8, 24))

    def test_fixed_policies(self):
        for saved, expected in [((0, 1), {2: 48, 3: 16}),
                                ((0, 2), {1: 32, 3: 32}),
                                ((0, 2, 4), {3: 64})]:
            values = list(product(range(2), repeat=len(saved)))
            encoding = tuple(values.index(tuple(h[j] for j in saved))
                             for h in product(range(2), repeat=6))
            policies = tuple(read_missing(dict(zip(saved, v))) for v in values)
            scores = score_controls(len(saved), encoding, policies)
            self.assertEqual(Counter(map(sum, scores)), expected)
            for h, row in zip(product(range(2), repeat=6), scores):
                if saved == (0, 1):
                    self.assertEqual(row, (h[4:] == (0, 0), True, True))
                elif saved == (0, 2):
                    self.assertEqual(row, (h[5] == 0, h[5] == 0, True))
            if len(saved) == 2:
                self.assertEqual(sum(map(sum, scores)) + sum(map(all, scores)), 160)
            else:
                with self.assertRaises(ValueError):
                    score_controls(2, encoding, policies)

    def test_retention_panel(self):
        panel = retention_panel()
        self.assertEqual(len(set(panel)), 25)
        # Use the raw spectral windows to find a control that distinguishes
        # every history in a proposed merger. No depth-two tree can do so.
        bits = list(product(range(2), repeat=6))
        worlds = [tuple(tuple(5 if d else 12 for d in h[j:j+2])
                        for j in (0, 2, 4)) for h in bits]
        for u, v in combinations(range(9), 2):
            cell = [h for h in panel if h % 16 in (u, v)]
            self.assertTrue(any(len({answers(worlds[h], c) for h in cell}) == len(cell)
                                for c in (1, 2)))
            self.assertTrue(all(max(n, len(cell)-n) > 2 for n in
                                (sum(bits[h][j] for h in cell) for j in range(6))))

        keep, *_, lost = retention_examples()
        for example, failures in [(keep, []), (lost, [(8, 2)])]:
            _, missing, ids, trees = example
            scores = score_controls(3, ids, trees, lost_first=missing)
            self.assertEqual([(h, c) for h in panel for c in range(3)
                              if not scores[h][c]], failures)

    def test_shorter_panels(self):
        def check(panel):
            encoding, policies = forgetful_policy(panel)
            self.assertEqual(encoding, encoding[:16]*4)
            scores = score_controls(3, encoding, policies)
            self.assertTrue(all(all(scores[h]) for h in panel))

        full = retention_panel()
        for omit in full:
            check(set(full) - {omit})
        # Every feasible histogram of suffix multiplicities through size 24.
        for counts in product(range(17), range(13), range(9), range(7)):
            sizes = [k for k, n in enumerate(counts, 1) for _ in range(n)]
            if len(sizes) <= 16 and 1 <= sum(sizes) <= 24:
                check([16*x+s for s, k in enumerate(sizes) for x in range(k)])

    def test_lost_group_converse_by_leaf_counts(self):
        # Relax the tree to four arbitrary outputs for each control. In
        # one row, k leaves predicting (x,y) cover at most k*degree worlds.
        # Joint successes there also require distinct (x,z) outputs.
        allocations = [k for k in product(range(5), repeat=4) if sum(k) == 4]

        @lru_cache(None)
        def limit(degrees, joint):
            ceilings = []
            for k in allocations:
                hits = [i*d for i, d in zip(k, degrees)]
                if sum(min(4, h) for h in hits) >= joint:
                    ceilings.append(sum(hits))
            return max(ceilings, default=None)

        profiles = set()
        for mask in product(range(2), repeat=16):
            if any(mask):
                rows = tuple(sorted(sum(mask[i:i+4]) for i in range(0, 16, 4)))
                cols = tuple(sorted(sum(mask[i::4]) for i in range(4)))
                profiles.add((rows, cols))
        self.assertEqual(len(profiles), 220)
        cells = set()
        for rows, cols in profiles:
            size = sum(rows)
            for j in range(9):
                if j*j > 16*size:
                    continue
                a, b = limit(rows, j), limit(cols, j)
                if a is not None and b is not None:
                    cells.add((size, 4*size+a+b, j))

        # Drop disjointness, retaining just eight cells of total size 16.
        for u, v, bound in [(1, 0, 160), (0, 1, 42), (1, 1, 192), (1, 2, 232)]:
            best = {0: 0}
            for _ in range(8):
                nxt = {}
                for n, score in best.items():
                    for size, c, j in cells:
                        if n+size <= 16:
                            nxt[n+size] = max(nxt.get(n+size, 0), score+u*c+v*j)
                best = nxt
            self.assertEqual(best[16], bound)

    def test_lost_first_group(self):
        cases = list(retention_examples())
        self.assertEqual(len(cases), 5)
        _, _, kept, trees = cases[0]
        with self.assertRaises(ValueError):
            score_controls(3, kept, trees, lost_first=True)
        targets = [(160, 96, 32), (152, 88, 40), (148, 84, 42)]
        for (_, lost, ids, policies), target in zip(cases[1:4], targets):
            self.assertTrue(lost)
            self.assertEqual(set(ids), set(range(8)))
            scores = score_controls(3, ids, policies, lost_first=True)
            self.assertEqual((sum(map(sum, scores)), sum(sum(r[1:]) for r in scores),
                              sum(map(all, scores))), target)
            self.assertTrue(all(row[0] for row in scores))
            if target[2] == 42:
                self.check_translations(ids[:16], policies)

    def test_demo_against_intensity_windows(self):
        # Independent traversal using raw first joins, then full window checks.
        for _, lost, ids, policies in retention_examples():
            scores = score_controls(3, ids, policies, lost_first=lost)
            for h, bits in enumerate(product(range(2), repeat=6)):
                values = [5 if b else 12 for b in bits]
                world = tuple(zip(values[::2], values[1::2]))
                for c, node in enumerate(policies[ids[h]]):
                    seen = set()
                    while len(node) == 3:
                        j, zero, one = node
                        self.assertNotIn(j, seen)
                        seen.add(j)
                        a, b = spectrum(values[j])[1:3]
                        node = one if a > b else zero
                    self.assertLessEqual(len(seen), 2)
                    self.assertEqual(scores[h][c], node == sum(answers(world, c), ()))

    def check_translations(self, ids, policies):
        def translate(node, mask, c):
            if len(node) == 6:
                return tuple(v if i//2 == c else v ^ mask[i] for i, v in enumerate(node))
            i, zero, one = node
            if mask[i]:
                zero, one = one, zero
            return i, translate(zero, mask, c), translate(one, mask, c)

        totals = [0] * 64
        for shift, mask in enumerate(product(range(2), repeat=6)):
            enc = tuple(ids[s ^ (shift % 16)] for s in range(16)) * 4
            table = tuple(tuple(translate(tree, mask, c) for c, tree in enumerate(row))
                          for row in policies)
            scores = score_controls(3, enc, table, lost_first=True)
            for h, row in enumerate(scores):
                totals[h] += all(row)
        self.assertEqual(totals, [42] * 64)

    def test_unique_single_control_design(self):
        # Loss vectors on the 128 cases that require x. Full rank mod 257
        # certifies full rank over the rationals, so equal loss of 1/4
        # for every listed policy uniquely fixes all case probabilities.
        basis = {}
        bits = tuple(product(range(2), repeat=4))

        def record(ids, policies):
            scores = score_controls(3, tuple(ids)*4, tuple(policies), lost_first=True)
            self.assertTrue(all(row[0] for row in scores))
            loss = [int(not hit) for row in scores for hit in row[1:]]
            self.assertEqual(sum(loss), 32)
            for j in range(128):
                if not loss[j]:
                    continue
                if j not in basis:
                    inv = pow(loss[j], -1, 257)
                    basis[j] = [(v*inv) % 257 for v in loss]
                    break
                loss = [(v-loss[j]*w) % 257 for v, w in zip(loss, basis[j])]

        def tiling(pairs, vary=False):
            ids = [None] * 16
            policies = []
            for s, t in pairs:
                ids[s] = ids[t] = len(policies)
                a = dict(enumerate(bits[s], 2))
                common = {j: v for j, v in a.items() if bits[t][j-2] == v}
                policies.append((read_missing(common)[0], *read_missing(a)[1:]))
            record(ids, policies)
            if not vary:
                return
            # In a pair differing in one bit, guess one of three unknown
            # required bits after reading the other two. Flip one leaf.
            for m, (s, t) in enumerate(pairs):
                d = 6 - (s ^ t).bit_length()
                c = 1 if d >= 4 else 2
                known = {j: v for j, v in enumerate(bits[s], 2) if j != d}
                for guess in (0, 1, d):
                    root, left, right = read_missing({**known, guess: 0})[c]
                    for flip in range(-1, 4):
                        children = [list(left), list(right)]
                        if flip >= 0:
                            child = children[flip//2]
                            leaf = list(child[1+flip%2])
                            leaf[guess] ^= 1
                            child[1+flip%2] = tuple(leaf)
                        variant = list(policies)
                        row = list(variant[m])
                        row[c] = (root, *map(tuple, children))
                        variant[m] = tuple(row)
                        record(ids, variant)

        for delta in (1, 2, 4, 8):
            tiling([(s, s ^ delta) for s in range(16) if not s & delta], True)
        # Tile each 2x2 rectangle by columns and the rest by rows.
        for (a, b), (i, j) in product(combinations(range(4), 2), repeat=2):
            pairs = [(4*a+k, 4*b+k) for k in (i, j)]
            for y in range(4):
                row = [4*y+z for z in range(4) if y not in (a, b) or z not in (i, j)]
                pairs.extend(zip(row[::2], row[1::2]))
            tiling(pairs)
        self.assertEqual(len(basis), 128)

    def test_no_cross_control_state(self):
        leaf = (1,) * 6
        first = (0, leaf, (1, leaf, (0,) * 6))
        scores = score_controls(0, (0,)*64, ((first, leaf, leaf),))
        # Only branch zero can use the first two drops. Branch one must
        # guess them, even though branch zero can see them.
        self.assertEqual([sum(col) for col in zip(*scores)][1:], [4, 4])
        for bad in (lambda: leaf, list(leaf), (0, leaf, (0, leaf, leaf)),
                    (0, leaf, (1, leaf, (2, leaf, leaf))), (6, leaf, leaf)):
            with self.assertRaises(ValueError):
                score_controls(1, (0,)*64, ((first, leaf, leaf), (bad, leaf, leaf)))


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
