import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from periods import extract, period, summary


class Periods(unittest.TestCase):
    def test_strict_labels(self):
        for label in (
            "生效",
            "其他",
            "具時效性",
            "不生效",
            "生效 （生效期間：2025-12-25 - ）",
            "備註 2020-01-01 - 2030-01-01",
        ):
            self.assertIsNone(period(label))
        for span in ("2026-02-29 - 2026-04-01", "2026-11-01 - 2026-10-30"):
            with self.assertRaises(ValueError):
                period("生效 （生效期間：" + span + "）")

    def test_inclusive_boundaries(self):
        rows = [
            ("1", "partial", "部份生效 （生效期間：2026-12-12 - 2026-12-12）"),
            ("2", "in_force_label", "生效 （生效期間：2024-02-29 - 2026-12-11）"),
            ("3", "in_force_label", "生效 （生效期間：2026-12-13 - 2026-12-30）"),
            ("4", "in_force_label", "生效 （生效期間：2025-12-12 - 2026-12-12）"),
            ("5", "unknown", ""),
        ]
        result = list(extract(rows))
        self.assertEqual(
            [r[-1] for r in result], ["inside", "after", "before", "inside"]
        )
        self.assertEqual(summary(result)["period_partial"], 1)
