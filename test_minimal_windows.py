"""Checks for the finite spectrum example, independent of any agent run."""
from itertools import product
import unittest

from asdn.minimal_windows import answer_vector, bits, codebooks, single_peak, spectrum


class MinimalWindows(unittest.TestCase):
    def test_costs_and_all_joins(self):
        for n in range(2, 11):
            books = codebooks(n)
            self.assertEqual(len(books[n]), 2)
            self.assertEqual(bits(books[n]), 1)
            self.assertEqual(len(books[2]), 2**(n - 1))
            self.assertEqual(bits(books[2]), n - 1)
        self.assertEqual(len(books[3]), 114)
        self.assertEqual(bits(books[3]), 7)
        self.assertEqual(bits([True]), 0)

    def test_same_global_verdict_different_local_answers(self):
        a, b = (1, 1, 2), (1, 2, 2)
        self.assertEqual(answer_vector(a, 3), (False,))
        self.assertEqual(answer_vector(b, 3), (False,))
        self.assertNotEqual(answer_vector(a, 2)[0], answer_vector(b, 2)[0])

    def test_public_codebook_decodes_every_start(self):
        books = codebooks(6)
        for drops in product((False, True), repeat=5):
            values = spectrum(drops)
            for w, book in books.items():
                message = book.index(answer_vector(values[::2], w))
                self.assertLess(message, 2**bits(book))
                for start in range(7 - w):
                    window = values[2*start:2*(start+w)]
                    self.assertEqual(book[message][start], single_peak(window))

    def test_strict_rise_equality_and_bad_inputs(self):
        self.assertEqual(answer_vector((1, 3, 6), 2), (True, True))
        for scales, w in [((1, 0), 2), ((1, 2), 1), ((1, 2), 3), ((1, 2), 2.0)]:
            with self.assertRaises(ValueError):
                answer_vector(scales, w)
        with self.assertRaises(ValueError):
            codebooks(1)
        with self.assertRaises(ValueError):
            bits([])
