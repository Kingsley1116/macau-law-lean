"""Parse named headings, preserving the publisher's article boundaries."""

from harvest import BASIC, Path, decode, file, html, json, re, urljoin


def split(s, lang):
    pattern = r'<(?:h[1-6]|p)[^>]*>\s*(?:<b>)?<a name="([a-z0-9]+)"[^>]*>(.*?)</a>.*?</(?:h[1-6]|p)>'
    headings = list(re.finditer(pattern, s, re.I | re.S))
    chapter = section = 0
    result = {}
    for i, m in enumerate(headings):
        k, title = m.groups()
        end = (
            headings[i + 1].start()
            if i + 1 < len(headings)
            else s.find("</td>", m.end())
        )
        body = s[m.end() : end]
        if k in ("c10", "c11") or k.startswith("an"):
            body = re.split(
                r"<h3>中華人民共和國澳門特別行政區區旗圖案|<h3>.*?Bandeira Regional",
                body,
                flags=re.I,
            )[0]
        elif k.startswith("c4s") or k.startswith("s"):
            section = int(k[-1])
            continue
        elif k.startswith("c"):
            chapter = int(k[1:])
            section = 0
            continue
        if k in result:
            raise ValueError(k)
        node = html.fragment_fromstring(body, create_parent=True)
        blocks = [
            " ".join(el.text_content().split())
            for el in node.xpath(
                ".//h2|.//h3|.//p[not(ancestor::td or ancestor::li)]|.//tr[not(.//tr)]|.//li"
            )
        ]
        if k.startswith("a") and k[1:].isdigit() and not any(blocks):
            raise ValueError(k)
        result[k] = dict(
            heading=html.fromstring(title).text_content(),
            text="\n".join(filter(None, blocks)),
            chapter=chapter,
            section=section,
            links=[urljoin(BASIC[lang], a) for a in node.xpath(".//a/@href")],
        )
    expected = [
        "pr",
        *[f"a{i}" for i in range(1, 146)],
        "an1",
        "c10",
        "an2",
        "c11",
        "an3",
    ]
    if list(result) != expected:
        raise ValueError(set(expected) ^ result.keys())
    return result


def extract():
    data = {l: split(decode(file(u).read_bytes(), l), l) for l, u in BASIC.items()}
    for k in data["cn"]:
        for attr in ("chapter", "section"):
            assert data["cn"][k][attr] == data["pt"][k][attr], k
    return data


if __name__ == "__main__":
    d = extract()
    Path(".cache/basic.json").write_text(json.dumps(d, ensure_ascii=False))
    for k, v in d["cn"].items():
        print(k, v["text"][:90])
