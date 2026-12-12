"""Each catalogue result has one source filter and one way of pairing."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import availability


def edition(source="", pdf="", volume="", notice="", recovered=False):
    e = [
        "title",
        "",
        "《公報》第18期, 1978/05/06",
        source,
        "stored" if source else "unlinked",
        "",
        pdf,
        "",
        [] if recovered else [[1, 3]],
        "",
        volume,
    ]
    if notice:
        e.append({"empty": notice})
    return e


class CatalogueCoverage(unittest.TestCase):
    def test_precedence_of_reader_filters(self):
        web = edition("act.asp")
        page = edition("act.asp", notice="no-version")
        pdf = edition("act.asp", pdf="one.pdf", notice="pdf-notice")
        issue = edition(volume="bo.pdf")
        extract = edition(volume="five.pdf#page=3")
        for left, right, result in [
            (web, web, "parallel"),
            (web, pdf, "web"),
            (web, page, "web"),
            (edition("raw.PDF"), issue, "pdf"),
            (pdf, page, "pdf"),
            (page, edition(), "empty"),
            (extract, issue, "extract"),
            (issue, edition(), "volume"),
            (edition(), edition(), "listing"),
        ]:
            with self.subTest(result=result):
                self.assertEqual(availability.source_format([left, right]), result)
                self.assertEqual(availability.source_format([right, left]), result)

    def test_one_count_for_each_record_basic_law_kept_apart(self):
        e = edition("act.asp")
        pair = ["1", e, deepcopy(e), 0, None]
        data = {
            "BL": ["BL", e, e],
            "1": pair,
            "2": ["2", edition("act.asp", recovered=True), e],
            "print-a": ["print-a", edition(), edition()],
            "pdf-b": ["pdf-b", edition("act.pdf"), edition("act.pdf")],
            "cn1-5": ["cn1-5", e, None],
            "pt2-9": ["pt2-9", None, e],
        }
        counts = availability.summarize(data)["1978"]
        self.assertEqual([counts[k] for k in availability.PAIRS], [1] * 6)
        self.assertEqual(
            [counts[k] for k in availability.FORMATS], [2, 2, 1, 0, 0, 0, 1]
        )
        self.assertEqual(counts["records"], 6)
        pair[2][2] = "1977/05/06"
        with self.assertRaises(AssertionError):
            availability.summarize(data)
