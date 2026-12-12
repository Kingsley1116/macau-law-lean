"""Small reproductions of historical Gazette index markup."""

import unittest
from unittest.mock import patch

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import legacy
from harvest import norm

BASE = "https://bo.dsaj.gov.mo/bo/i/89/10/bo10.asp"
PDF = "https://images.bo.dsaj.gov.mo/bo/i/89/10/item.pdf"
ICON = f'<a href="{PDF}"><img></a>'
CN = "第7/SAAEJ/91號批示"
PT = "Despacho n.º 64/GM/97"
ABSTRACT = "<ul><li>que renova a nomeação.</li></ul>"


class IndexTests(unittest.TestCase):
    def test_order_heading_and_later_citation(self):
        for heading in (
            f"<b>{ICON}</b>{CN} ",
            f"<b>{ICON}</b><span><strong>{CN}</strong></span><b> </b>",
            f"{ICON}<b>{CN}</b>——",
            f"{ICON}<b>{CN}</b>",
        ):
            row = f"<li>{heading}關於撤銷<b>第9/GM/89號批示</b></li>"
            self.assertEqual(legacy.pdf_index(BASE, row), {norm(CN): {PDF}})

    def test_comma_inside_heading(self):
        row = f"<li><b>{ICON}Despacho, n.º 29/GM/89</b>, que atribui...</li>"
        self.assertEqual(
            legacy.pdf_index(BASE, row), {norm("Despacho n.º 29/GM/89"): {PDF}}
        )

    def test_standalone_heading(self):
        for text in (PT, PT.replace("º ", "º")):
            row = f"{ICON}<strong>{text}</strong>{ABSTRACT}"
            self.assertEqual(legacy.pdf_index(BASE, row), {norm(PT): {PDF}})

    def test_incomplete_or_unrelated_markup(self):
        for row in (
            f"{ICON}<b>{PT}</b>",
            f"{ICON}<b>{PT}</b><hr>{ABSTRACT}",
            f"{ICON}<b>{PT}</b>5{ABSTRACT}",
            f"{ICON} veja <b>{PT}</b>{ABSTRACT}",
            f"Segundo {ICON}<b>{PT}</b>{ABSTRACT}",
            f"{ICON}<b>{PT}</b><ul></ul>",
            f"<li>{ICON}見<b>{CN}</b> 關於...</li>",
            f"<li>{ICON}</li><li><b>{CN}</b> 摘要</li>",
            f"<li>{ICON}<ul><li>{CN} 關於選舉</li></ul></li>",
            f"<li>{ICON}<hr>{CN} 關於選舉</li>",
            f"<li>{ICON}<b>{CN}</b>書 摘要</li>",
            f"<li>{ICON}<b>{PT}</b>5, que...</li>",
        ):
            with self.subTest(row=row):
                index = legacy.pdf_index(BASE, row)
                self.assertFalse({norm(CN), norm(PT)} & index.keys())

    def test_only_unlinked_leading_headings(self):
        for row in (
            f'<li>{ICON}<a href="item.asp">{CN}</a> 關於選舉</li>',
            f"<li>{CN} 關於選舉，見{ICON}<b>第9/GM/89號批示</b></li>",
            f"<li>{ICON}Resumo, ver <b>Despacho, n.º 64/GM/97</b></li>",
            f"<li>{ICON}<b>第8/GM/91號批示</b> 撤銷<b>{CN}</b></li>",
            f"<li>{ICON.replace(PDF, 'https://example.com/a.pdf')}{CN} 關於選舉</li>",
        ):
            index = legacy.pdf_index(BASE, row)
            self.assertFalse({norm(CN), norm(PT)} & index.keys())

    def test_distinct_links_remain_ambiguous(self):
        row = f"{ICON}<b>{PT}</b>{ABSTRACT}"
        second = PDF.replace("item", "other")
        index = legacy.pdf_index(BASE, row + row + row.replace(PDF, second))
        self.assertEqual(index[norm(PT)], {PDF, second})
        with patch.object(legacy, "issue_pdfs", return_value=index):
            self.assertEqual(
                legacy.linked_pdf({"url": BASE, "lang": "pt", "title": PT}), ""
            )
