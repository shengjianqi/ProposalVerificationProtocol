"""Independent check using peak search and a depth-first weighted proof."""
import unittest
from itertools import product

from asdn.minimal_windows import single_peak, spectrum
from asdn.window_bound import MULTIPLICITIES, certify, layers
from asdn.window_timing import verify


def direct_peak_mask(drops, start):
    return single_peak(spectrum(drops)[2*start:2*start+6])


def verify_maximum():
    # Distinct unreplicated records. Use direct peak tests on actual integers.
    records = list(product((False, True), repeat=9))
    weights = [int(MULTIPLICITIES[sum(d << j for j, d in enumerate(ds))])
               for ds in records]
    planes = [sum(1 << i for i, w in enumerate(weights) if (w >> b) & 1)
              for b in range(max(weights).bit_length())]

    def load(mask):
        return sum(bin(mask & p).count("1") << i for i, p in enumerate(planes))

    # Explicit unary truth tables on all join positions. Constants repeat.
    options = []
    for start in range(8):
        truth = [direct_peak_mask(ds, start) for ds in records]
        allowed = set()
        for j in range(9):
            for lut in product((False, True), repeat=2):
                allowed.add(sum(1 << i for i, ds in enumerate(records)
                                if lut[ds[j]] == truth[i]))
        if len(allowed) != 20:
            raise AssertionError("incomplete policy family")
        options.append(allowed)

    def search(mask, order):
        if not order:
            return load(mask)
        best = 0
        for option in options[order[0]]:
            child = mask & option
            if load(child) >= 132:
                best = max(best, search(child, order[1:]))
        return best

    return search((1 << 512)-1, (7, 5, 3, 1, 0, 2, 4, 6))


class ExactReadback(unittest.TestCase):
    def test_weighted_lower_bound(self):
        self.assertEqual(certify(), (1079, 132, 4))
        self.assertEqual(verify_maximum(), 132)

    def test_negative_control(self):
        # All weight on one input is no certificate. Constant policies suffice.
        self.assertGreater(layers("1" + "0"*511, 1)[-1], 0)

    def test_timing(self):
        self.assertEqual(verify(), ((114, 151), (8, 7, 4), (9216, 4608, 4608)))
