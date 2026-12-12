"""Check language-specific references, conservative matching and Lean replay."""

import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from confirmations import code, joined, label_check, printed, table


class Confirmations(unittest.TestCase):
    def test_exact_serial(self):
        self.assertEqual(code("第1/76號法令", "cn"), "dl-1/76")
        self.assertEqual(code("第1/76/M號法律", "cn"), "lei-1/76/M")
        self.assertEqual(code("Decreto-Lei n.º 1/76/M", "pt"), "dl-1/76/M")
        self.assertEqual(code("Lei n.º 1/76/M", "pt"), "lei-1/76/M")
        self.assertFalse(code("Despacho n.º 1/76/M", "pt"))
        self.assertFalse(code("第1/76/M號法令第一條", "cn"))

    def test_headings_and_dates(self):
        self.assertEqual(
            printed("Lei n.º 13/91/M, 18 de Novembro", "pt"),
            ("lei-13/91/M", "1991-11-18"),
        )
        self.assertEqual(
            printed("Decreto-Lei n.º 1/76, de 8 de Março", "pt"),
            ("dl-1/76", "1976-03-08"),
        )
        for bad in [
            "二月三十一日第1/76號法令",
            "二月十日第1/76號法令第一條",
            "三月八日第1/75號法令",
        ]:
            with self.assertRaises(ValueError):
                printed(bad, "cn")
        lines = [
            "附件一",
            "法令",
            "1.",
            "一月三日第1/94/M號法令",
            "附件二",
            "2.",
            "一月三日第2/94/M號法令",
        ]
        self.assertEqual(table(lines, "cn", 1), [("4", "dl-1/94/M", "1994-01-03")])
        lines[2] = "2."
        with self.assertRaises(ValueError):
            table(lines, "cn", 1)
        with self.assertRaises(ValueError):
            table(["附件一", "1.", "一月三日第1/94/M號法令"], "cn", 1)

    def test_catalogue_disagreement_is_retained(self):
        entry = [
            None,
            ["第1/76/M號法令", "", "1976/03/08"],
            ["Decreto-Lei n.º 1/76", "", "1976/03/08"],
            None,
            None,
        ]
        index = {"38946": [None, None, None], "2365": entry}
        day = "1976-03-08"
        parts = {("38946", l): [("12", "dl-1/76", day)] for l in ["pt", "cn"]}
        (x,) = joined(index, parts)
        self.assertEqual(
            x[9:14], ["2365", "dl-1/76/M", "dl-1/76", day, "catalogue-serial"]
        )
        index["other"] = entry
        (x,) = joined(index, parts)
        self.assertEqual((x[9], x[13]), ("-", "missing"))
        parts["38946", "cn"] = [("12", "lei-1/76", day)]
        (x,) = joined(index, parts)
        self.assertEqual((x[9], x[13]), ("-", "serial"))
        parts["38946", "cn"] = [("12", "dl-1/76", "1976-03-07")]
        (x,) = joined(index, parts)
        self.assertEqual(x[13], "date")

    def test_label_is_not_substituted(self):
        def check(s):
            return label_check(["", "", "", s], "11/2017")

        self.assertEqual(check("不生效 經第xxx號法律確定不生效"), "placeholder")
        self.assertEqual(check("不生效 經第20/2019號法律確定不生效"), "different")
        self.assertEqual(check("不生效 經第11/2017號法律確定不生效"), "same")
        self.assertEqual(check("不生效"), "other")

    @unittest.skipUnless(os.getenv("TEST_LEAN"), "Lean required")
    def test_order_and_dates_in_lean(self):
        cmd = [".lake/build/bin/mocheck", "--confirmations"]
        s = "45420\t4\t1\t10\tdl-1/94/M\t19940103\t9\tdl-1/94/M\t19940101\t12301\tdl-1/94/M\tdl-1/94/M\t19940103\n"
        self.assertEqual(
            subprocess.check_output(cmd, input=s, text=True), "45420\t1\t12301\tdate\n"
        )
        for invalid in (
            s + s,
            s.replace("\t1\t10", "\t3\t10"),
            s + s.replace("\t1\t10", "\t2\t11"),
        ):
            p = subprocess.run(
                cmd, input=invalid, text=True, check=False, capture_output=True
            )
            self.assertNotEqual(p.returncode, 0)
