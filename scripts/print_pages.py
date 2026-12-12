"""Reviewed start pages of catalogue items in shared original Gazette PDFs.

PRINT_PAGES maps (item ID, language) to (parent ID, HTML fragment without
the hash sign, one-based PDF page, printed Gazette page). Each location
was checked against the item's own heading and the number in the page
header. Earlier mentions in the parent and contents lists are excluded.

HTML_SHA256 pins the raw parent HTML by (parent ID, language). PDF_SHA256
maps each parent ID to the digest of its original PDF.
"""

HTML_SHA256 = {
    ("13217", "pt"): "7605fc342ac4bc0a43c75f686165f5e4be7868a4acd2cc8d587bff226644c5aa",
    ("13529", "cn"): "2e2e899285d531af3afada4da03715265256dc70339eed86627de5bc8e512a27",
    ("13529", "pt"): "5ae1e8bf521315277776515818f4aca15b7815c232b42cd34d7f3b3981bb98df",
    ("18319", "cn"): "a4b0cfb03411dd32a8f54e5d22f84fc506faf6617b1cb68a36f815b0edf82780",
    ("18319", "pt"): "473b50ec90cc7125de0e436effb770d35c20d59d6a0f081a90d7ecbda536c263",
    ("21890", "cn"): "d96f5b0aa5fffdc2dfbd8720bcfc155d4b673a5a6733030e7d067a7c64496093",
    ("21890", "pt"): "539c1a76780a12fbc03152da83488788a815013a385bdd8dd22655fdc5fa42c8",
    ("39294", "cn"): "f4045c3d70108f41793c2600119f92022d79a7b26474d0e00478a2f27dab8390",
    ("39294", "pt"): "4342d9f9dea9440edab1a8b42e1aa7022e5f455e591496920ccd7b1beed68048",
}

PDF_SHA256 = {
    "13217": "4ccf13fefb058dd02be1dd00d6d6d9672d73e1d0b43c22ebd075fbfac6e97457",
    "13529": "1619569595965b894b50f3546031b16ce886024bb31a11ba251e5ee802d4cb7d",
    "18319": "617bf1dbe20aa5e9a17f93c12ff25b719636a59db74639b2166c3f59896af885",
    "21890": "2787b516102ef838b7d4b6d0980c3ef15a476da4379be2ec1bcec53aba42d94f",
    "39294": "1fd0177d132427fc809e3f8f33664127d25f324d4e905cdbe4e110502b9878bb",
}


def _aviso_5(item, fragment, *, cn, pt):
    """Aviso 5/1999 prints the two texts in sequence. PDF page 1 is p. 351."""
    return {
        (item, "cn"): ("18319", fragment, cn, cn + 350),
        (item, "pt"): ("18319", fragment, pt, pt + 350),
    }


PRINT_PAGES = {
    # Despachos 8-D/94 and 2-D/95 appear in Portuguese only.
    ("13219", "pt"): ("13217", "8d", 2, 561),
    ("13216", "pt"): ("13217", "2d", 8, 567),
    # Estatuto do Advogado, republished after the amending provisions.
    ("13528", "cn"): ("13529", "ea", 4, 1946),
    ("13528", "pt"): ("13529", "ea", 4, 1946),
    # Aviso 5/1999. In both languages "5" marks the Gazette header and
    # "A5" marks the decision approving the Basic Law Committee proposal.
    **_aviso_5("18357", "2", cn=38, pt=38),  # Decision on the Basic Law
    **_aviso_5("18360", "3", cn=38, pt=38),  # Establishment of the Region
    **_aviso_5("18362", "4", cn=39, pt=40),  # First government, assembly and judiciary
    **_aviso_5("18364", "A5", cn=40, pt=41),  # Basic Law Committee proposal
    **_aviso_5("18366", "6", cn=41, pt=42),  # Portuguese text of the Basic Law
    **_aviso_5("18368", "7", cn=42, pt=42),  # Nationality
    **_aviso_5("18371", "8", cn=43, pt=47),  # Previously applicable laws
    **_aviso_5("18373", "9", cn=49, pt=51),  # Preparatory Committee rules
    **_aviso_5("18375", "10", cn=53, pt=53),  # December 1999 holidays
    **_aviso_5("18376", "11", cn=54, pt=54),  # 2000 holidays
    **_aviso_5("18377", "12", cn=55, pt=55),  # Anti-corruption, audit and customs
    **_aviso_5("18378", "13", cn=55, pt=56),  # Basic Law, Article 24(2)
    **_aviso_5("18379", "14", cn=57, pt=58),  # First government offices
    **_aviso_5("18380", "15", cn=58, pt=59),  # Public service insignia, seals and flags
    **_aviso_5("18381", "16", cn=59, pt=59),  # Judicial nominations committee
    **_aviso_5("18382", "17", cn=60, pt=61),  # First Chief Executive's preparatory work
    **_aviso_5("18383", "18", cn=61, pt=62),  # Oaths of office
    **_aviso_5("18384", "19", cn=64, pt=64),  # First legislature's preparatory work
    **_aviso_5("18385", "20", cn=64, pt=65),  # Confirmation of deputies and vacancies
    **_aviso_5("18386", "21", cn=65, pt=66),  # Municipal bodies
    **_aviso_5("18387", "22", cn=66, pt=69),  # Formation of the Selection Committee
    **_aviso_5("18388", "23", cn=71, pt=73),  # Regional flag and emblem
    **_aviso_5("18389", "24", cn=76, pt=77),  # Selection of the first Chief Executive
    **_aviso_5("18390", "25", cn=78, pt=80),  # Deputies to the Ninth NPC
    **_aviso_5("18391", "26", cn=81, pt=82),  # Selection Committee election
    **_aviso_5("18392", "27", cn=82, pt=83),  # Selection Committee membership list
    **_aviso_5("18393", "28", cn=84, pt=85),  # Formation of the first legislature
    **_aviso_5("18394", "29", cn=86, pt=87),  # Formation of the judiciary
    # IACM table. The title repeats on later pages, so use Chapter I, Article 1.
    ("21891", "cn"): ("21890", "tab", 4, 1600),
    ("21891", "pt"): ("21890", "tab", 32, 1628),
    # Lei do Hino Nacional follows the decision adding it to Annex III.
    ("40164", "cn"): ("39294", "114", 2, 1542),
    ("40164", "pt"): ("39294", "114", 2, 1542),
}
