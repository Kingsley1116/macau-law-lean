"""Read document blocks, never treating a missing anchor as a whole instrument."""

from hashlib import sha256
import re
import subprocess
import unicodedata
from functools import lru_cache
from urllib.parse import unquote, urldefrag, urljoin

from harvest import clean, decode, file
from lxml import etree, html

digits = "零一二三四五六七八九"
scales = {"十": 10, "百": 100, "千": 1000, "萬": 10000}
zhdigits = "〇零一二三四五六七八九十百千萬兩"
numerals = f"[{zhdigits}0-9]+"


# Some historic transcriptions use a circle or an O as a zero in serial
# notation. Keep letter suffixes, placeholders and the original blocks intact.
DIGIT_ARTICLE = re.compile(r"第[一二三四五六七八九][一二三四五六七八九零〇○ＯO]{1,5}條")
ZERO_FORMS = str.maketrans("○ＯO", "〇〇〇")


def article_digits(s):
    if "第" not in s or ("○" not in s and "Ｏ" not in s and "O" not in s):
        return s
    return DIGIT_ARTICLE.sub(lambda m: m[0].translate(ZERO_FORMS), s)


def number(s):
    s = s.replace("〇", "零").replace("兩", "二")
    if s.isascii() and s.isdigit():
        return int(s)
    if not any(x in s for x in scales):
        return int("".join(str(digits.index(c)) if c in digits else c for c in s))
    n = v = 0
    for c in s:
        if c == "萬":
            n = (n + v) * 10000
            v = 0
        elif c in scales:
            n += (v or 1) * scales[c]
            v = 0
        else:
            v = int(c) if c.isdigit() else digits.index(c)
    return n + v


def roman(s):
    table = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)
    vals = [table[c] for c in s.upper()]
    return sum(-a if a < b else a for a, b in zip(vals, vals[1:] + [0]))


def tidy(s):
    return " ".join(s.split())


def fold(s):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", s.lower())
        if not unicodedata.combining(c)
    )


@lru_cache(16)
def pdf_text(path, content_sha):
    """A shared scan has one text layer. Bind the cached result to its bytes."""
    p = subprocess.run(
        ["pdftotext", "-layout", str(path), "-"],
        capture_output=True,
        timeout=40,
        check=True,
    )
    return p.stdout.decode("utf8", "replace")


@lru_cache(40)
def source(url, lang):
    path = file(url)
    raw = path.read_bytes()
    if raw.startswith(b"%PDF"):
        try:
            return pdf_text(path, sha256(raw).digest()), {}
        except (OSError, subprocess.SubprocessError):
            return "", {}
    s = decode(raw, lang)
    anchors = {}
    for m in re.finditer(
        r"""<a\b[^>]*?\b(?:name|id)\s*=\s*["']?([^\s'">]+)""", s, re.I
    ):
        anchors.setdefault(m[1], []).append(m.start())
    for name, positions in anchors.items():
        if len(positions) == 2 and repeated_heading(s, name, *positions):
            anchors[name] = positions[:1]
    return s, anchors


def repeated_heading(s, name, first, second):
    """Only coalesce a ficha and its immediately repeated numbered heading."""
    if not name.isdecimal() or fiche_start(s, first) == first:
        return False
    if TOP.search(s, first, second):
        return False
    # E.g. one anchor labels the metadata and another the short title below it.
    # Reject intervening body text, or two headings with different identifiers.
    names = re.findall(r"<h[1-6]\b", s[first:second], re.I)
    if len(names) != 2:
        return False
    title = re.search(
        r"<h2>\s*第([^<>]+?)號[^<>]*</h2>\s*<h3>\s*$", s[first:second], re.I
    )
    short = re.match(r"<a\b[^>]*>\s*第([^<>]+?)號[^<>]*</a>\s*</h3>", s[second:], re.I)
    return bool(
        title and short and title[1] == short[1] and title[1].split("/")[0] == name
    )


# This proclamation publishes 28 further named texts on the same page.
NATIONAL = re.compile(r"/bo/i/1999/01/aviso05(?:_cn)?\.asp$", re.I)
NOTICE = re.compile(r"/avisosoficiais(?:_cn)?\.asp$", re.I)


def named_sections(base):
    return bool(NOTICE.search(base) or NATIONAL.search(base))


NAMED = re.compile(r"""<h3\b[^>]*>\s*(?=<a\b[^>]*?\b(?:name|id)\s*=)""", re.I)


EXTRACT_PAGE = re.compile(r"/extractos(?:_cn)?\.asp$", re.I)
EXTRACT_MARKER = re.compile(
    r"<(?:h3|p)\b[^>]*>[^<>]*?(?=<a\b[^>]*?\b(?:name|id)\s*=)", re.I
)


def notice_section(s, anchors, frag, boundaries, markers=NAMED):
    """Keep a named agency or dispatch separate from the next Gazette notice."""
    places = anchors.get(unquote(frag), [])
    if len(places) != 1:
        return extract_section(s, anchors, frag, boundaries)
    pos = places[0]
    starts = {m.end(): m.start() for m in markers.finditer(s)}
    if pos not in starts:
        return extract_section(s, anchors, frag, boundaries)
    section, problem = extract_section(s, anchors, frag, boundaries)
    if problem:
        return "", problem
    end = min((start for n, start in starts.items() if n > pos), default=len(s))
    return s[starts[pos] : min(end, pos + len(section))], ""


FICHE = re.compile(r"""<table\b[^>]*\bclass=['"]ficha(?:cn|pt)?['"][^>]*>""", re.I)
TOP = re.compile(r"""<table\b[^>]*\bclass=['"]fichatop(?:cn|pt)?['"][^>]*>""", re.I)


def fiche_start(s, pos):
    """If a name belongs to a nested metadata table, include the whole box."""
    before = max(0, pos - 640)
    matches = list(FICHE.finditer(s, before, pos))
    if (
        matches
        and TOP.search(s, matches[-1].end(), pos)
        and "</table" not in s[matches[-1].end() : pos].lower()
    ):
        return matches[-1].start()
    return pos


def extract_section(s, anchors, frag, boundaries):
    locs = anchors.get(unquote(frag), [])
    if len(locs) != 1:
        return "", "anchor-missing" if not locs else "anchor-duplicate"
    pos = locs[0]
    cuts = {unquote(name) for name in boundaries}
    start = fiche_start(s, pos)
    # An adjacent official metadata box separates instruments even if its
    # anchor was omitted from this catalogue or not successfully resolved.
    end = len(s)
    for name, places in anchors.items():
        for loc in places:
            if not pos < loc < end:
                continue
            begin = fiche_start(s, loc)
            if name in cuts or begin != loc:
                end = min(end, begin)
    return s[start:end], ""


# The 1966 selector names a missing anchor. The 1962 anchor lies *inside*
# the heading. Both ordinances end before the annex in French. The fragment
# remains the publisher's exact URL. Do not manufacture a new public anchor.
ORDINANCES = {
    "https://bo.dsaj.gov.mo/bo/i/66/50/decretolei47302.asp#22323": (
        "d639ec2772e87f528e1f7b2291d74d47dbba776c93664a96cce553e9f94b81ef",
        "<h2>Portaria n.º 22 323</h2>",
    ),
    "https://bo.dsaj.gov.mo/bo/i/62/11/decretolei44148.asp#19004": (
        "dcf4837d1de4a5c0988dd2e4dcf0a836c9b5ab4d6be12b2bd60c50327d7feee0",
        '<h2><a name="19004">Portaria n.º 19004</a></h2>',
    ),
}


def ordinance(url, lang):
    if lang != "pt" or url not in ORDINANCES:
        return ""
    digest, heading = ORDINANCES[url]
    base, _ = urldefrag(url)
    if sha256(file(base).read_bytes()).hexdigest() != digest:
        return ""
    s, anchors = source(base, lang)
    if s.count(heading) != 1 or len(anchors.get("fra", [])) != 1:
        return ""
    start = s.index(heading)
    end = s.rfind("<hr>", start, anchors["fra"][0])
    return s[start:end] if end > start and "<h2>" not in s[start + 4 : end] else ""


def document(url, lang, boundaries):
    base, frag = urldefrag(url)
    s, anchors = source(base, lang)
    if not s:
        return [], [], "no-text"
    if s.lstrip().startswith("%PDF") or base.lower().endswith(".pdf"):
        lines = [tidy(t) for t in s.splitlines() if t.strip()]
        return lines, [], "pdf" if lines else "no-text"
    if frag:
        if url in ORDINANCES:
            s = ordinance(url, lang)
            problem = "" if s else "unverified-heading"
        elif EXTRACT_PAGE.search(base):
            s, problem = notice_section(s, anchors, frag, boundaries, EXTRACT_MARKER)
        else:
            section = notice_section if named_sections(base) else extract_section
            s, problem = section(s, anchors, frag, boundaries)
        if problem:
            return [], [], problem
    s = (
        re.split(
            r'<!-- Google tag|<img[^>]+title=[\'"](?:返回目錄|Voltar ao)', s, flags=re.I
        )[0]
        if frag
        else s
    )
    # Remove metadata tables (including title and amendment history), never their linked law.
    try:
        tree = html.fromstring(s)
    except (etree.ParserError, ValueError):
        return [], [], "html-error"
    for e in tree.xpath(
        '//script|//style|//noscript|//table[starts-with(@class,"ficha")]'
    ):
        e.drop_tree()
    blocks = []
    links = []
    # The Gazette often wraps the only text in a PDF viewer. A heading,
    # a publication date and a download prompt cannot support a text match.
    prompt = "PDF文本" if lang == "cn" else "Disponível em formato PDF"
    translation_missing = lang == "cn" and ("沒有中文版" in s or "無中文版" in s)
    cover = ("iframe" in s or "IFRAME" in s) and any(
        f.get("src").lower().split("#", 1)[0].endswith(".pdf")
        for f in tree.xpath("//iframe[@src]")
    )
    for node in tree.xpath(
        "//h1|//h2|//h3|//h4|//h5|//h6|//p|//li[not(.//p)]|//td[not(.//p or .//table or .//li or .//h2 or .//h3)]"
    ):
        t = tidy(node.text_content())
        if not t or t.startswith(
            (
                "請使用Adobe",
                "請使用 Adobe",
                "Para visualizar",
                "Para a leitura",
                "Versão PDF optimizada",
                "[ ^ ]",
                "[葡文版本]",
                "[中文版",
                "[Versão chinesa]",
            )
        ):
            continue
        if t in (
            "《公報》原始 PDF 版本",
            "Versão original em formato PDF",
            "《公報》原始PDF版本",
        ):
            continue
        if not links and len(blocks) == 1 and blocks[0] == t:
            continue
        if (
            (cover or translation_missing)
            and t not in (prompt, "—")
            and not node.tag.startswith("h")
        ):
            # Retain real paragraphs after a viewer (e.g. 14668), including
            # short operative text. Some covers list further downloads.
            if not any(
                tidy(a.text_content()) == t and a.get("href").lower().endswith(".pdf")
                for a in node.xpath(".//a[@href]")
            ):
                cover = translation_missing = False
        blocks.append(t)
        for a in node.xpath(".//a[@href]"):
            label = tidy(a.text_content())
            if label:
                links.append((len(blocks), label, clean(urljoin(base, a.get("href")))))
    if translation_missing and any(t.replace(" ", "") == "[葡文版本]" for t in blocks):
        return [], [], "no-version"
    if cover and prompt in blocks:
        return [], [], "pdf-notice"
    return (
        blocks,
        links,
        (
            "empty"
            if not blocks
            else "encoding"
            if any("�" in x for x in blocks)
            else "html"
        ),
    )


HEADING = re.compile(
    rf"^第({numerals})(?:[-－]([a-z]+))?(卷|編|章|分節|節|條)(?:之([{zhdigits}]+)|[-－]([a-z]+))?$"
)
PT = re.compile(
    r"^(livro|titulo|capitulo|seccao|secao|subseccao|subsecao|artigo)\s+(\d+|[ivxlcdm]+)(?:[-–]([a-z]+))?(?:\.?[º°o])?(?:[-–]([a-z]+))?$",
    re.I,
)
INLINE_CN = re.compile(
    rf"^第({numerals})(?:(?:[-－]|——)([A-Za-z]+))?條(?:\s+|[：:]\s*|——\s*|(?=（[^（）]{{1,46}}）$))(?=\S)"
)
INLINE_PT = re.compile(
    r"^(?:Artigo|Art\.)\s*(\d+)\.[º°](?:\s*[-–]\s*([A-Z])(?=\s+—))?\s+(?:(?:—|-)\s*)?(?=[A-ZÀ-ÖØ-Þ]|\d+\.\s|§)"
)
PARAGRAPH = re.compile(rf"^(?:([{zhdigits}]+)(?:、|[.．]\s)|(\d+)\.\s)")
ITEM = re.compile(rf"^(?:[（(]([{zhdigits}\d]+)[）)]|([a-z]|\d+)\)\s)")
ANNEX = re.compile(
    r"^附件([一二三四五六七八九十0-9]*)$|^anexo(?:\s+([ivxlcdm]+|\d+))?$"
)


FOOTNOTES = re.compile(r"\s*(?:\*+(?:\s*[,，]\s*\*+)*|\(\*+\)|（\*+）)$")
LETTER_SEP = re.compile(r"\s*[-－–]\s*(?=[a-z])", re.I)


def heading(t):
    # A small number of Civil Code headings begin with a control byte.
    # The unmodified block and the source file remain in the evidence.
    t = article_digits(t.lstrip("\x04"))
    if len(t) <= 60 and t.startswith(("第", "Artigo", "ARTIGO", "artigo", "Art.")):
        # Check a complete heading before an inline title. Otherwise the
        # space in "第六百五十二條 - A" makes this look like another 652.
        short = FOOTNOTES.sub("", t) if "*" in t else t
        if m := re.fullmatch(rf"第({numerals})條([A-Z])", short):
            return "A", str(number(m[1])) + "-" + m[2]
        if any(c in short for c in "-－–"):
            joined = LETTER_SEP.sub("-", short)
            if HEADING.fullmatch(joined.lower()) or PT.fullmatch(joined):
                short = joined
        t = short
        if m := re.fullmatch(r"Art\.\s*(\d+)\.[º°]", t):
            return "A", str(int(m[1]))
    if m := INLINE_CN.match(t):
        return "A", str(number(m[1])) + ("-" + m[2].upper() if m[2] else "")
    if m := INLINE_PT.match(t):
        return "A", str(int(m[1])) + ("-" + m[2] if m[2] else "")
    if m := re.match(rf"^第({numerals})章[：:]\s*\S", t):
        return "C", str(number(m[1]))
    if m := re.match(r"^CAPÍTULO ([IVXLCDM]+) — \S", t):
        return "C", str(roman(m[1]))
    if len(t) > 50:
        return None
    t = fold(t.strip(" \u3000").strip("*").strip())
    if t in ("artigo unico", "獨一條", "單一條"):
        return "A", "1"
    if m := HEADING.fullmatch(t):
        letter = m[2] or m[5]
        suffix = (
            "-" + str(number(m[4])) if m[4] else "-" + letter.upper() if letter else ""
        )
        return dict(卷="B", 編="T", 章="C", 節="S", 分節="U", 條="A")[m[3]], str(
            number(m[1])
        ) + suffix
    if m := PT.fullmatch(t):
        k = dict(
            livro="B",
            titulo="T",
            capitulo="C",
            seccao="S",
            secao="S",
            subseccao="U",
            subsecao="U",
            artigo="A",
        )[m[1]]
        letter = m[3] or m[4]
        return k, str(int(m[2]) if m[2].isdigit() else roman(m[2])) + (
            "-" + letter.upper() if letter else ""
        )
    if m := ANNEX.fullmatch(t):
        return "X", str(
            number(m[1])
            if m[1]
            else roman(m[2])
            if m[2] and not m[2].isdigit()
            else m[2] or 1
        )


def quotations(blocks):
    """Retain the outer quotation across nested quoted terms and paragraphs."""
    opening = closing = None
    depth = 0
    for i, t in enumerate(blocks, 1):
        if not depth:
            if t.startswith(("“", "«", "「")) and heading(t[1:]):
                opening = t[0]
            elif match := re.search(r"seguinte redac[cç][aã]o\s*:\s*«", t, re.I):
                opening = "«"
                t = t[match.end() - 1 :]
            else:
                continue
            closing = {"“": "”", "«": "»", "「": "」"}[opening]
        yield i
        depth = max(0, depth + t.count(opening) - t.count(closing))


GROUP_CN = re.compile(rf"第({numerals})條([至及])第({numerals})條\**")
GROUP_PT = re.compile(r"Artigo (\d+)\.?[º°] ([ae]) Artigo (\d+)\.?[º°]\**", re.I)


def range_note(text, following):
    """A range of repealed articles in a consolidation is one heading."""
    if len(text) > 64 or not following.startswith("*"):
        return ""
    if m := GROUP_CN.fullmatch(article_digits(text)):
        if not re.match(r"^\*\s*已廢止", following):
            return ""
    elif m := GROUP_PT.fullmatch(text):
        if not re.match(r"^\*\s*Revogad[oa]s?\b", following, re.I):
            return ""
    else:
        return ""
    a, b = number(m[1]), number(m[3])
    # "And" names just the two endpoints. It covers a closed interval
    # only if the two consecutive numbers leave no intermediate articles.
    if m[2].lower() in ("及", "e") and b != a + 1:
        return ""
    return f"{a}..{b}" if 0 < a < b else ""


NAVIGATION_PT = ["Despacho n.º 115/GM/99", "REGULAMENTO DE NAVEGAÇÃO AÉREA DE MACAU"]
NAVIGATION_CN = ["第115/GM/99號批示", "澳門空中航行規章"]


def navigation_regulation(blocks):
    """No Artigo headings in this regulation. Its appendices restart numbering."""
    if blocks[1:3] == NAVIGATION_CN:
        first, appendix, contents = "第一部分", "附則", "目錄"
    elif blocks[1:3] == NAVIGATION_PT:
        first, appendix, contents = "PARTE I", "APÊNDICES", "ÍNDICE"
    else:
        return []
    try:
        start = blocks.index(first)
        end = blocks.index(appendix, start)
    except ValueError:
        return []
    numbers = []
    for i in range(start + 1, end):
        line = blocks[i]
        if m := re.match(r"^(\d+)\.(?=\s|（)", line):
            numbers.append(("A", m[1], 0, i + 1))
        elif first == "第一部分" and line.startswith("7.3（1）"):
            # The Chinese HTML alone prints "7.3". The print originals on
            # pp. 3048 and 2977 agree on 73. Never change the source text.
            if (
                sha256(line.encode()).hexdigest()
                == "e6ad73eb662f23b0ba5e3ba64fad34b1d09574c2a739eb396842f2bae4a392cd"
            ):
                numbers.append(("A", "73", 0, i + 1))
    if [label for _, label, _, _ in numbers] != list(map(str, range(1, 90))):
        return []
    schedules = []
    for i in range(end + 1, len(blocks)):
        line = blocks[i]
        if line == contents:
            break
        if m := re.fullmatch(r"(?:附則|APÊNDICE\s*)(\d+)(?:\.º)?", line):
            schedules.append(("X", m[1], 0, i + 1))
    if [label for _, label, _, _ in schedules] != list(map(str, range(1, 17))):
        return []
    return numbers + schedules


def structure(blocks):
    if specific := navigation_regulation(blocks):
        return specific
    parents = {}
    nodes = []
    quoted = set(quotations(blocks))
    order = "XBTCSUAPI"
    for pos, t in enumerate(blocks, 1):
        if pos in quoted:
            continue
        h = heading(t)
        if (
            t in ("《收費表》", "Tabela de Preços")
            and 1 < pos < len(blocks)
            and blocks[pos - 2] == "———"
            and heading(blocks[pos]) == ("C", "1")
        ):
            k, label = "X", "1"
        elif pos < len(blocks) and (group := range_note(t, blocks[pos])):
            k, label = "R", group
        elif h:
            k, label = h
        elif "A" in parents and (m := PARAGRAPH.match(t)):
            k, label = "P", str(number(m[1] or m[2]))
        elif "A" in parents and (m := ITEM.match(t)):
            k, label = "I", str(number(m[1])) if m[1] else m[2]
        else:
            continue
        for below in order[order.index("A" if k == "R" else k) :]:
            parents.pop(below, None)
        nodes.append((k, label, max(parents.values(), default=0), pos))
        if k != "R":
            parents[k] = len(nodes)
    return nodes


def annex_start(nodes, blocks):
    """One-based first annex position. Later numbering belongs to other scopes."""
    return next((pos for k, label, parent, pos in nodes if k == "X"), len(blocks) + 1)
