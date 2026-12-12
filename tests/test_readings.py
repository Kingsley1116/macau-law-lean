"""The small reader must not pretend to expose a full source cache."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import readings
from publish import gz


class Readings(unittest.TestCase):
    def test_study_text_round_trip(self):
        src = [["第一條", "甲"], [[2, "self", "1", 1]], [[1, "1"]], "local.pdf"]
        sample = readings.text_only(src)
        self.assertFalse(sample[-1])
        self.assertEqual(src[-1], "local.pdf")
        original = {"cn": sample}
        ids, script = readings.encode({"10": original, "20": original}, gz)
        self.assertEqual(ids["10"], ids["20"])
        with tempfile.TemporaryDirectory() as wd:
            path = Path(wd, "readings.js")
            path.write_text(script)
            payloads = readings.load({"readings": ids}, path)
            self.assertEqual(len(payloads), 1)
            self.assertEqual(readings.decode(payloads[ids["10"]]), original)
            with self.assertRaises(ValueError):
                readings.load({"readings": {}}, path)
            path.write_text(script.replace(payloads[ids["10"]], "old"))
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                readings.load({"readings": ids}, path)
            path.write_text(script + "\n")
            with self.assertRaisesRegex(ValueError, "Invalid readings"):
                readings.load({"readings": ids}, path)
