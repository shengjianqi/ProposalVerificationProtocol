"""Synthetic records only. No weather data or measurement clients."""

import json
import unittest
from asdn.evidence import prepare


def day(i):
    return f"2025-01-{i:02}T00:00:00Z"


class AsOfTests(unittest.TestCase):
    def setUp(self):
        self.request = dict(
            as_of=day(4),
            target_start=day(5),
            target_end=day(6),
            unit="degC",
            local=["target-id"],
            external=["reference-id"],
        )
        self.local = dict(
            series="target-id",
            start=day(1),
            end=day(2),
            available=day(3),
            unit="degC",
            value=-1.75,
            source_sha256="a" * 64,
        )
        self.ref = dict(
            self.local, series="reference-id", value=2.125, source_sha256="b" * 64
        )

    def view(self, rows, external=False):
        return prepare(self.request, rows, external=external)

    def test_access_and_aliases(self):
        local, receipt = self.view([self.local, self.ref])
        augmented, _ = self.view([self.local, self.ref], True)
        self.assertEqual(local["series"]["s0"], augmented["series"]["s0"])
        self.assertNotIn("s1", local["series"])
        self.assertEqual(augmented["series"]["s1"][0]["value"], 2.125)
        self.assertEqual(len(receipt["selected"]), 1)
        for secret in ("target-id", "reference-id", "2025", "a" * 64):
            self.assertNotIn(secret, json.dumps(augmented))
        self.assertEqual(local["target_offset_s"], 86400)
        self.assertEqual(
            local["series"]["s0"],
            [dict(end_age_s=172800, duration_s=86400, value=-1.75)],
        )

    def test_future_and_excluded_values_cannot_change_receipt(self):
        late = dict(self.local, available=day(5), value=object())
        hidden = dict(self.ref, value=object())
        self.assertEqual(self.view([self.local]), self.view([late, hidden, self.local]))

    def test_as_of_revision_and_withdrawal(self):
        change = dict(self.local, available=day(4), value=12.5, source_sha256="d" * 64)
        future = dict(change, available=day(7), value=33)
        a = self.view([change, self.local, future])
        self.assertEqual(a, self.view([future, self.local, change]))
        self.assertEqual(a[0]["series"]["s0"][0]["value"], 12.5)
        self.assertEqual(a[1]["selected"][0]["source_sha256"], "d" * 64)
        v, r = self.view([self.local, dict(change, value=None)])
        self.assertFalse(v["series"]["s0"])
        self.assertTrue(r["selected"][0]["withdrawn"])

    def test_unusable_evidence(self):
        for change in (
            dict(available=None),
            dict(end=day(4)),
            dict(start=day(2)),
            dict(value=True),
            dict(value=float("nan")),
            dict(unit="K"),
            dict(source_sha256=""),
            dict(answer=1),
            dict(available="07:00"),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.view([dict(self.local, **change)])
        with self.assertRaises(ValueError):
            self.view([self.local, self.local])

    def test_illegal_split(self):
        for change in (
            dict(target_start=day(3)),
            dict(external=["target-id"]),
            dict(local=[]),
        ):
            with self.assertRaises(ValueError):
                prepare(dict(self.request, **change), [], external=True)
