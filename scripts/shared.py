"""Match an anchored text to the checked start page in its host's original PDF."""

from typing import NamedTuple

from print_pages import HTML_SHA256, PDF_SHA256, PRINT_PAGES

KEYS = PRINT_PAGES.keys() | HTML_SHA256.keys()
FIELDS = "id lang parent fragment url bytes sha256 page printed_page"


class Location(NamedTuple):
    parent: str
    fragment: str
    page: int
    printed: str

    def display(self):
        return {"parent": self.parent, "page": self.page, "printed": self.printed}


def references(editions, pdfs):
    """Only reuse page numbers on the exact reviewed text and scan.

    The two language versions are assessed separately. In particular, a
    Portuguese heading is not evidence of a corresponding Chinese text.
    """
    matches = {}
    for key, (parent, fragment, page, printed) in sorted(PRINT_PAGES.items()):
        host = parent, key[1]
        if key in pdfs or key not in editions or host not in editions:
            continue
        item, whole = editions[key], editions[host]
        if (
            item["state"] == whole["state"] == "stored"
            and whole["source"]
            and "#" not in whole["source"]
            and item["source"] == whole["source"] + "#" + fragment
            and item["issue"] == whole["issue"]
            and item["sha256"] == whole["sha256"] == HTML_SHA256[host]
            and pdfs.get(host) == PDF_SHA256[parent]
        ):
            matches[key] = Location(parent, fragment, page, str(printed))
    return matches
