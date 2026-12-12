"""Join language records, produce evidence and a static, network-free reader."""

import base64
import csv
import gzip
import hashlib
import io
import json
import os
import sys
from collections import Counter, defaultdict
from contextlib import ExitStack, contextmanager
from pathlib import Path
from urllib.parse import urldefrag

import readings
import shared
import scan_checks
import periods
from addresses import addresses, article_index
from analysis import KINDS, compare, definition_edges, metrics
from basic import BASIC, extract
from codes import adoptions, code_page, same_supplement
from dates import explicit as dates
from catalogue import LIST, ROOT, entries, page, page_overlap
from harvest import file
from legacy import align, linked_pdf
from locations import extract_scan, PRINT_PAGE
import confirmations
import scopes
import counterparts
import passages
import instalments
from parse import document, structure, annex_start
from rules import rules
from status import classify, diploma_code, status_table, linked as linked_status
from pdf_sources import original, alternative
from targets import inspect, published
from volumes import volume

RESULTS = Path("results")
SITE = Path("site")
LOCAL = SITE / "local"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pack(data):
    return (
        json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def gz(data):
    return base64.b64encode(
        gzip.compress(pack(data).encode(), compresslevel=6, mtime=0)
    ).decode()


@contextmanager
def replacing(name):
    """Keep the previous file readable until its replacement is closed."""
    path = Path(name)
    temp = path.with_name(f".{path.name}.{os.getpid()}.part")
    try:
        yield temp
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def save(name, text):
    with replacing(name) as tmp:
        tmp.write_text(text, encoding="utf8")


@contextmanager
def writer(name, headers):
    with (
        replacing(name) as tmp,
        tmp.open("wb") as raw,
        # The atomic temporary name contains a PID. Do not put it in the archive.
        gzip.GzipFile(
            filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=6
        ) as g,
        io.TextIOWrapper(g, encoding="utf8", newline="") as f,
    ):
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        if headers:
            out.writerow(headers.split())
        yield out.writerow


def connect_pdf(url):
    """Let a file:// browser use the stored PDF without a second copy."""
    p = file(url)
    local = LOCAL / "pdf" / p.name[:2] / (p.name + ".pdf")
    if not local.is_symlink():
        local.parent.mkdir(parents=True, exist_ok=True)
        local.symlink_to(os.path.relpath(p, local.parent))
    if not local.samefile(p):
        raise ValueError(("Unexpected PDF destination", local))
    return p.name


def metadata(path, records, partial):
    """Find PDFs from these exact input rows, even during a redirect repair."""
    pdfs = Path(".cache/pdf") / path.name
    statuses = Path(".cache/status") / path.name
    if not partial:
        for item in (pdfs, statuses):
            if not item.is_file():
                raise ValueError(("missing metadata partition", item))
        saved = json.loads(pdfs.read_text())
        labels = json.loads(statuses.read_text())
    expected = {}
    for r in records:
        key = r["id"]
        url = original(r)
        if url:
            expected[key] = (url, file(url).is_file())
        if not partial and key in labels:
            link = linked_status(r)
            if labels.pop(key)[0].replace("/pt-mo/", "/zh-mo/") != link:
                raise ValueError(("outdated LegisMac link", path, key))
    if not partial:
        if labels:
            raise ValueError(("extra LegisMac entries", path))
        if {k: value[0] for k, value in saved.items()} != {
            k: value[0] for k, value in expected.items()
        }:
            raise ValueError(("outdated original PDF links", path))
        for key, (_, ok) in saved.items():
            if ok and not expected[key][1]:
                raise ValueError(("missing previously stored PDF", path, key))
    result = {k: (url, ok, "metadata", "") for k, (url, ok) in expected.items()}
    for r in records:
        key = r["id"]
        primary, ok = expected.get(key, ("", False))
        if ok:
            if r["source"] == primary:
                result[key] = (primary, ok, "document", "")
        elif extra := alternative(r, primary):
            if review := scan_checks.secondary(r, extra):
                r["scan"] = {"review": review}
                result.pop(key, None)
            else:
                result[key] = (extra, file(extra).is_file(), "issue", primary)
    return result


def collect(partial):
    pairs = defaultdict(dict)
    boundaries = defaultdict(set)
    counts = {}
    locations = []
    pdf_partitions = {}
    for lang in ["cn", "pt"]:
        total, _, last, _ = page(LIST / (lang + "1"))
        count = 0
        previous = None
        for i in range(1, last + 1):
            path = Path(".cache/resolved") / f"{lang}{i}"
            if partial and not path.exists():
                continue
            source = LIST / path.name
            size, n, num, _ = page(source)
            assert (size, n, num) == (total, i, last), source
            rows = json.loads(path.read_text())
            pdf_partitions[path] = metadata(path, rows, partial)
            for line, (orig, r) in enumerate(
                zip(entries(source), rows, strict=True), 1
            ):
                assert r["id"] == orig["id"] and r["summary"] == orig["summary"], path
                assert orig["lang"] == r["lang"] == lang and orig["issue"] == r["issue"]
                r["issue_fragment"] = urldefrag(orig["url"]).fragment
                record = r["id"]
                if scan_checks.apply(r):
                    del pdf_partitions[path][record]
                count += 1
                if (
                    line == 1
                    and previous
                    and previous[0] + 1 == i
                    and page_overlap(previous[1], orig)
                ):
                    first = previous[1]["id"]
                    pairs[first][lang]["locations"].append([i, line])
                    if pairs[first][lang]["source"] != r["source"]:
                        raise ValueError(
                            ("conflicting repeated sources", first, record, lang)
                        )
                    locations.append((lang, i, line, record, first, "overlap"))
                    continue
                previous = (i, orig)
                if lang in pairs[record]:
                    raise ValueError(
                        ("duplicate id away from page boundary", record, lang)
                    )
                locations.append((lang, i, line, record, record, "listed"))
                if not record.isdigit() and not r["source"]:
                    r["state"] = "unlinked"
                    # Retain the item link even when no file was retrieved.
                    # A rejected but archived scan has separate evidence.
                    if not r.get("listed_source") and (missing := linked_pdf(r)):
                        if not file(missing).is_file():
                            r.update(unavailable_url=missing, via="missing-issue-pdf")
                if whole := code_page(r):
                    r["contents_url"] = r["source"]
                    r["source"] = whole
                r["locations"] = [[i, line]]
                pairs[record][lang] = r
                if r["source"]:
                    u, frag = urldefrag(r["source"])
                    if frag:
                        boundaries[u].add(frag)
        if not partial:
            assert count == total
        counts[lang] = count
    return pairs, boundaries, counts, locations, pdf_partitions


def basicText(data):
    out = []
    for k, cn in data["cn"].items():
        pt = data["pt"][k]
        out.append(
            [
                k,
                cn["chapter"],
                cn["section"],
                cn["heading"],
                pt["heading"],
                cn["text"],
                pt["text"],
                cn["links"],
                pt["links"],
            ]
        )
    references = {}
    for l in ["cn", "pt"]:
        current = 0
        index = {}
        blocks = basicBlocks(data[l])
        nodes = structure(blocks)
        starts = {i: n for k, n, p, i in nodes if k == "A"}
        for i in range(1, len(blocks) + 1):
            current = starts.get(i, current)
            index[i] = current
        _, mentions, _, _ = metrics(blocks, l, nodes, [], True)
        refs = {}
        for pos, target, scope in mentions:
            if scope == "self":
                refs.setdefault(index[pos], set()).add(int(target))
        references[l] = {k: sorted(v) for k, v in refs.items()}
    assert references["cn"] == references["pt"]
    save(
        SITE / "basic.js",
        "window.BASIC="
        + pack(out)
        + ";\nwindow.RULES="
        + pack(rules())
        + ";\nwindow.INTERNAL="
        + pack(references["cn"])
        + ";\n",
    )


def basicBlocks(d):
    b = []
    for k, v in d.items():
        if not k.startswith("a") or not k[1:].isdigit():
            continue
        b.append(v["heading"])
        b.extend(v["text"].splitlines())
    return b


def run(partial):
    LOCAL.mkdir(exist_ok=True, parents=True)
    RESULTS.mkdir(exist_ok=True)
    pairs, boundaries, counts, locations, pdf_partitions = collect(partial)
    # Preserve the original list counts and all positions. A verified
    # counterpart has a source but no listing ID or page of its own.
    recovered = list(
        counterparts.recover(r for pair in pairs.values() for r in pair.values())
    )
    stats = Counter()
    for entry in recovered:
        k, lang = entry["id"], entry["lang"]
        assert lang not in pairs[k]
        pairs[k][lang] = entry
        base, fragment = urldefrag(entry["source"])
        if fragment:
            boundaries[base].add(fragment)
        stats["counterpart_" + lang] += 1
    aliases = align(pairs)
    flags = Counter()
    overlaps = set()
    with writer(
        RESULTS / "listing.tsv.gz", "lang page row listing_id id relation"
    ) as output:
        for lang, number, line, listed, record_key, relation in locations:
            if relation == "overlap":
                overlaps.add((lang + str(number), listed))
                stats["overlap_" + lang] += 1
            output(
                [
                    lang,
                    number,
                    line,
                    listed,
                    aliases.get(record_key, record_key),
                    relation,
                ]
            )
    del locations
    with writer(RESULTS / "indexes.tsv.gz", "role url path bytes sha256") as output:
        for part in sorted(LIST.glob("[cp]*[0-9]")):
            url = f"{ROOT}/{part.name[:2]}/legis/list/a/?p={part.name[2:]}"
            output(["list", url, part, part.stat().st_size, sha(part.read_bytes())])
        for u in sorted(
            {r["url"] for row in pairs.values() for r in row.values() if r["url"]}
        ):
            p = file(u)
            if p.exists():
                output(["issue", u, p, p.stat().st_size, sha(p.read_bytes())])
    statuses = status_table(pairs, aliases)
    linked = {}
    with writer(
        RESULTS / "status.tsv.gz", "id group source title publication label sha256"
    ) as output:
        for key in sorted(pairs):
            u, title, date, label = statuses.get(key, [""] * 4)
            code = diploma_code(u)
            group = classify(label)
            stats["status_" + group] += 1
            if code:
                linked[code] = (key, group) if code not in linked else None
            output(
                [
                    key,
                    group,
                    u,
                    title,
                    date,
                    label,
                    sha(file(u).read_bytes()) if u else "-",
                ]
            )

    dates_to_check = list(
        periods.extract(
            (key, classify(row[3]), row[3]) for key, row in sorted(statuses.items())
        )
    )
    stats.update(periods.summary(dates_to_check))
    with writer(RESULTS / "periods.tsv.gz", periods.FIELDS) as output:
        for period_row in dates_to_check:
            output(period_row)

    def add_pdf(url, index):
        if url not in index:
            local_pdfs[url] = connect_pdf(url)
            with file(url).open("rb") as f:
                index[url] = (
                    file(url).stat().st_size,
                    hashlib.file_digest(f, "sha256").hexdigest(),
                )

    pdfs = {}
    pdf_files = {}
    local_pdfs = {}
    with writer(
        RESULTS / "pdf.tsv.gz", "id lang url bytes sha256 via unavailable_url"
    ) as output:
        for part, items in sorted(pdf_partitions.items()):
            lang = part.name[:2]
            for doc, (url, ok, via, unavailable) in sorted(items.items()):
                if (part.name, doc) in overlaps:
                    continue
                doc = aliases.get(doc, doc)
                if doc not in pairs or lang not in pairs[doc]:
                    continue
                if ok:
                    add_pdf(url, pdf_files)
                    pdfs[doc, lang] = url
                    if via == "issue":
                        stats["pdf_from_issue"] += 1
                output(
                    [doc, lang, url, *pdf_files.get(url, (0, "-")), via, unavailable]
                )
        for entry in recovered:
            doc, lang = entry["id"], entry["lang"]
            url = original(entry)
            if file(url).is_file():
                add_pdf(url, pdf_files)
                pdfs[doc, lang] = url
            output([doc, lang, url, *pdf_files.get(url, (0, "-")), "metadata", ""])
    stats["pdfs"] = len(pdf_files)
    stats["pdf_records"] = len(pdfs)
    # Shared scans are already counted under their host, once per URL.
    reviewed = {}
    for k, lang in shared.KEYS:
        if item := pairs.get(k, {}).get(lang):
            digest = (
                sha(file(item["source"]).read_bytes())
                if item["state"] == "stored"
                else "-"
            )
            reviewed[k, lang] = dict(item, sha256=digest)
    shared_pages = shared.references(
        reviewed, {k: pdf_files[pdfs[k]][1] for k in reviewed if k in pdfs}
    )
    shared_urls = {}
    with writer(RESULTS / "shared.tsv.gz", shared.FIELDS) as output:
        for (k, lang), (parent, fragment, page, printed) in shared_pages.items():
            url = pdfs[parent, lang]
            shared_urls[k, lang] = url
            output([k, lang, parent, fragment, url, *pdf_files[url], page, printed])
    stats["shared_records"] = len(shared_pages)
    stats["shared_pdfs"] = len(set(shared_urls.values()))
    # A code and the adopting instrument keep separate edition identifiers.
    approvals = {}
    with writer(
        RESULTS / "adoptions.tsv.gz", "id lang adopting_id url bytes sha256"
    ) as output:
        records = (
            (
                k,
                lang,
                r["title"],
                r["summary"],
                r["source"],
                r.get("contents_url", ""),
                pdfs.get((k, lang), ""),
            )
            for k, pair in pairs.items()
            for lang, r in pair.items()
            if r["state"] == "stored"
        )
        for k, parent, pdf in adoptions(records):
            approvals[k] = parent
            for lang in ("cn", "pt"):
                output([k, lang, parent, pdf, *pdf_files[pdf]])
    stats["codes_with_approval"] = len(approvals)
    stats["adopting_diplomas"] = len(set(approvals.values()))
    volumes = {}
    volume_files = {}
    extract_files = {}
    with writer(
        RESULTS / "volumes.tsv.gz", "id lang url bytes sha256 scope printed_page page"
    ) as output:
        for doc, pair in sorted(pairs.items()):
            for lang, r in sorted(pair.items()):
                if scan := extract_scan(r):
                    volumes[doc, lang] = scan
                    add_pdf(scan, extract_files)
                    stats["extract_records"] += 1
                    output(
                        [
                            doc,
                            lang,
                            scan,
                            *extract_files[scan],
                            "extract",
                            PRINT_PAGE,
                            scan.split("#page=")[1],
                        ]
                    )
                    continue
                if review := r.get("scan", {}).get("review"):
                    stats["secondary_" + review["scan"]] += 1
                url = volume(r)
                if not url:
                    continue
                volumes[doc, lang] = url
                if file(url).is_file():
                    add_pdf(url, volume_files)
                    stats["volume_records"] += 1
                size, volume_hash = volume_files.get(url, (0, "-"))
                start = scan_checks.start(doc, url, volume_hash, lang)
                if start:
                    r.setdefault("scan", {})["start"] = start
                    stats["volume_starts"] += 1
                output(
                    [
                        doc,
                        lang,
                        url,
                        size,
                        volume_hash,
                        "issue",
                        start["printed"] if start else "",
                        start["page"] if start else "",
                    ]
                )
    stats["volumes"] = len(volume_files)
    stats["extracts"] = len(extract_files)
    stats["volume_links"] = len(volumes) - stats["extract_records"]
    docs = set()
    seen = {}
    cat = []
    annex_tables = {}
    cases = set(readings.STUDIES) | {r["candidate"] for r in scopes.reviewed().values()}
    portable = {}
    leads = []
    chunksums = []
    data = extract()
    basicText(data)
    basic_positions = {
        lang: article_index(structure(basicBlocks(data[lang]))) for lang in data
    }
    shared_addresses = defaultdict(set)
    pairs["BL"] = {
        lang: dict(
            source=url,
            state="stored",
            issue="1999",
            url=url,
            title="基本法" if lang == "cn" else "Lei Básica",
            summary="基本法" if lang == "cn" else "Lei Básica",
        )
        for lang, url in BASIC.items()
    }

    # Chunk files are optional for a checkout. Direct file:// works without fetch.
    def chunks():
        chunk = {}
        for key in sorted(pairs, key=lambda x: (0, int(x)) if x.isdigit() else (1, x)):
            if len(chunk) >= 200:
                yield chunk
                chunk = {}
            chunk[key] = pairs[key]
        if chunk:
            yield chunk

    with ExitStack() as stack:
        targets_log = stack.enter_context(
            writer(
                RESULTS / "targets.tsv.gz",
                "id lang via check issue_problem listed_source listed_sha256 observed source_date contents_url contents_sha256 unavailable_url refresh_url refresh_sha256",
            )
        )
        amounts = stack.enter_context(writer(RESULTS / "instalments.tsv.gz", None))
        balances = stack.enter_context(
            writer(
                RESULTS / "balances.tsv.gz",
                "id parts declared_cn declared_pt sum_cn sum_pt different_rows",
            )
        )
        aligned = stack.enter_context(writer(RESULTS / "passages.tsv.gz", None))
        observations = stack.enter_context(writer(RESULTS / "comparisons.tsv.gz", None))
        address_log = stack.enter_context(
            writer(
                RESULTS / "addresses.tsv.gz",
                "id lang block scope target destination blocks resolution",
            )
        )
        graphs = stack.enter_context(writer(RESULTS / "definitions.tsv.gz", None))

        def record_sets(key, kind, cn, pt):
            if not cn and not pt:
                return
            for value in [*cn, *pt]:
                if not value or value == "-" or any(c in value for c in ',\t\n"'):
                    raise ValueError(("invalid token", key, kind, value))
            observations(
                [
                    key,
                    kind,
                    ",".join(sorted(set(cn))) or "-",
                    ",".join(sorted(set(pt))) or "-",
                ]
            )
            stats["comparisons" if cn and pt else "only_one_side"] += 1

        commencement = stack.enter_context(
            writer(RESULTS / "dates.tsv.gz", "id lang block date scope")
        )
        edition = stack.enter_context(
            writer(
                "data/editions.tsv.gz",
                "id lang state bytes sha256 source issue_url issue title summary extraction listing_id issue_fragment",
            )
        )
        tree = stack.enter_context(writer(RESULTS / "trees.tsv.gz", None))
        refs = stack.enter_context(
            writer(RESULTS / "citations.tsv.gz", "id lang block scope target")
        )
        finding = stack.enter_context(
            writer(RESULTS / "review.tsv.gz", "id lang block kind observation")
        )
        paired = stack.enter_context(
            writer(RESULTS / "paired.tsv.gz", "id kind cn_only pt_only")
        )
        for batch, records in enumerate(chunks()):
            texts = {}
            for key, row in records.items():
                detail = {}
                sections = {}
                starts = {}
                bundle = {}
                for lang, r in sorted(row.items()):
                    state = r["state"]
                    blocks = []
                    links = []
                    digest = "-"
                    size = 0
                    parsed = "none"
                    if state == "stored":
                        url = r["source"]
                        base = urldefrag(url).url
                        path = file(url)
                        if base not in seen:
                            raw = path.read_bytes()
                            seen[base] = len(raw), sha(raw)
                        size, digest = seen[base]
                        docs.add(digest)
                        if key == "BL":
                            blocks = basicBlocks(data[lang])
                            parsed = "basic"
                        else:
                            blocks, links, parsed = document(
                                url, lang, boundaries[base]
                            )
                    if key != "BL":
                        audit = "none"
                        if state == "stored":
                            audit, choice, _ = inspect(
                                r["source"], lang, r["title"], r["issue"]
                            )
                            # The index may describe the main issue while the
                            # code and its adopting law appear in its supplement.
                            if (
                                audit == "wrong-date"
                                and key in approvals
                                and r.get("contents_url")
                            ):
                                parent = pairs[approvals[key]][lang]
                                stamp = published(r["source"], lang)
                                if (
                                    same_supplement(r, parent, stamp)
                                    and stamp == published(parent["source"], lang)
                                    and inspect(r["source"], lang, r["title"])[0]
                                    == "matched"
                                ):
                                    audit, choice = "approval-date", r["source"]
                                    r["approval_date"] = stamp
                            if not partial and choice != r["source"]:
                                raise ValueError(
                                    ("Review source heading", key, lang, audit)
                                )
                        old = r.get("listed_source", "")
                        stamp = (
                            published(r["source"], lang) if state == "stored" else ""
                        )
                        index_page = r.get("contents_url", "")
                        if index_page:
                            stats["code_contents"] += 1
                        if stamp:
                            stats["target_dated"] += 1
                        stats["target_" + audit] += 1
                        if old:
                            stats["target_conflicts"] += 1
                        redirect = r.get("refresh_url", "")
                        if redirect:
                            stats["html_redirects"] += 1
                        if r.get("via") == "missing-issue-pdf":
                            stats["missing_issue_pdfs"] += 1
                        if r.get("via") == "paired-code":
                            stats["paired_code_bodies"] += 1
                        targets_log(
                            [
                                key,
                                lang,
                                r.get("via", "issue" if r["source"] else "none"),
                                audit,
                                r.get("issue_problem", ""),
                                old,
                                sha(file(old).read_bytes()) if old else "-",
                                r.get("observed", ""),
                                stamp,
                                index_page,
                                sha(file(index_page).read_bytes())
                                if index_page
                                else "-",
                                r.get("unavailable_url", ""),
                                redirect,
                                sha(file(redirect).read_bytes()) if redirect else "-",
                            ]
                        )
                    nodes = structure(blocks)
                    if parsed == "html":
                        ds = dates(blocks, lang)
                        limit = annex_start(nodes, blocks)
                        for pos, d in ds:
                            commencement(
                                [key, lang, pos, d, "host" if pos < limit else "annex"]
                            )
                        ds = [x for x in ds if x[0] < limit]
                        if len(ds) == 1:
                            starts[lang] = ds[0][1]
                    if "scan" in r.get("scan", {}):
                        stats["scan_" + r["scan"]["scan"]] += 1
                    stats[state] += 1
                    stats["parse_" + parsed] += 1
                    if (
                        state == "stored"
                        and not blocks
                        and not r["source"].lower().endswith(".pdf")
                    ):
                        r["no_text"] = parsed
                    if blocks:
                        stats["with_blocks"] += 1
                    if key in confirmations.LAWS and parsed == "html":
                        annex_tables[key, lang] = confirmations.table(
                            blocks, lang, confirmations.LAWS[key][1]
                        )
                    edition(
                        [
                            key,
                            lang,
                            state,
                            size,
                            digest,
                            r["source"],
                            r["url"],
                            r["issue"],
                            r["title"],
                            r["summary"],
                            parsed,
                            ""
                            if r.get("via") == "issue-counterpart"
                            else r.get("id", key),
                            r.get("issue_fragment", ""),
                        ]
                    )
                    if key == "BL":
                        assert [a[1] for a in nodes if a[0] == "A"] == list(
                            map(str, range(1, 146))
                        ), lang
                    tree(
                        [
                            key,
                            lang,
                            state,
                            size,
                            digest,
                            *[":".join(map(str, node)) for node in nodes],
                        ]
                    )
                    stats["nodes"] += len(nodes)
                    stats["articles"] += sum(node[0] == "A" for node in nodes)
                    stats["range_notes"] += sum(node[0] == "R" for node in nodes)
                    edges = definition_edges(blocks)
                    if edges:
                        graphs([key, lang, *[f"{i}:{j}" for _, _, i, j in edges]])
                        stats["definition_edges"] += len(edges)
                    targets, mentions, explicit, issues = metrics(
                        blocks, lang, nodes, links, key == "BL", edges
                    )
                    if parsed == "html":
                        sections[lang] = passages.align(article_index(nodes), mentions)
                    internal = []
                    for (
                        ident,
                        language,
                        pos,
                        scope,
                        target,
                        dest,
                        hits,
                        decision,
                    ) in addresses(
                        key,
                        lang,
                        mentions,
                        explicit,
                        article_index(nodes),
                        basic_positions[lang],
                    ):
                        address_log(
                            [
                                ident,
                                language,
                                pos,
                                scope,
                                target,
                                dest,
                                ",".join(map(str, hits)) or "-",
                                decision,
                            ]
                        )
                        if decision in ("ambiguous", "outside"):
                            cases.add(key)
                        if decision == "ambiguous":
                            issues.append(("ambiguous", pos, target))
                        stats["address_" + decision] += 1
                        stats["lookups_" + scope] += 1
                        if len(hits) == 1:
                            shared_addresses[key, scope, target].add(lang)
                            if scope == "self":
                                internal.append([pos, "self", target, hits[0]])
                    stats["mentions"] += len(mentions)
                    stats["explicit"] += len(explicit)
                    for pos, target, scope in mentions:
                        refs([key, lang, pos, scope, target])
                    for pos, scope, target in explicit:
                        refs([key, lang, pos, scope, target])
                        if scope == "D" and linked.get(target):
                            dest, group = linked[target]
                            stats["resolved_links"] += 1
                            if group in ("ceased", "repealed"):
                                issues.append(("historical", pos, f"{target} → {dest}"))
                    for kind, pos, obs in issues:
                        finding([key, lang, pos, kind, obs])
                        flags[kind] += 1
                        leads.append([key, lang, pos, kind, obs])
                    token = local_pdfs.get(
                        pdfs.get((approvals.get(key, key), lang))
                        or shared_urls.get((key, lang))
                        or volumes.get((key, lang)),
                        "",
                    )
                    if blocks or token:
                        if blocks and parsed != "pdf":
                            detail[lang] = targets
                        bundle[lang] = [
                            blocks,
                            [[pos, scope, target] for pos, scope, target in explicit]
                            + internal,
                            [[i, label] for k, label, p, i in nodes if k in ("A", "R")],
                            token,
                        ]
                agreed = None
                if starts and len(row) == 2:
                    record_sets(
                        key,
                        "date",
                        [starts["cn"]] if "cn" in starts else [],
                        [starts["pt"]] if "pt" in starts else [],
                    )
                if len(starts) == 2:
                    if starts["cn"] == starts["pt"]:
                        agreed = starts["cn"]
                        stats["paired_dates"] += 1
                    else:
                        paired([key, "date", starts["cn"], starts["pt"]])
                        flags["paired_date"] += 1
                        leads.append(
                            [
                                key,
                                "both",
                                0,
                                "paired_date",
                                starts["cn"] + " / " + starts["pt"],
                            ]
                        )
                if len(row) == 2:
                    stats["paired"] += 1
                    if key != "BL":
                        if key.startswith("print-"):
                            if not row["cn"]["url"]:
                                stats["paired_issue_number"] += 1
                            if (
                                len(
                                    {
                                        v["source"]
                                        for v in row.values()
                                        if v["source"].lower().endswith(".pdf")
                                    }
                                )
                                == 2
                            ):
                                stats["paired_checked_scans"] += 1
                        stats[
                            "paired_counterpart"
                            if any(
                                v.get("via") == "issue-counterpart"
                                for v in row.values()
                            )
                            else "paired_official"
                            if key.isdigit()
                            else "paired_" + key.split("-")[0]
                        ] += 1
                if len(detail) == 2:
                    stats["bilingual_text"] += 1
                    for kind in KINDS:
                        record_sets(
                            key,
                            kind,
                            detail["cn"].get(kind, []),
                            detail["pt"].get(kind, []),
                        )
                    for kind, cn, pt in compare(detail["cn"], detail["pt"]):
                        paired([key, kind, ",".join(cn), ",".join(pt)])
                        flags["paired_" + kind] += 1
                        leads.append(
                            [
                                key,
                                "both",
                                0,
                                "paired_" + kind,
                                ", ".join(cn) + " / " + ", ".join(pt),
                            ]
                        )
                schedule = []
                if len(sections) == 2:
                    schedule = instalments.paired(
                        row["cn"]["title"], bundle["cn"][0], bundle["pt"][0]
                    )
                    if schedule:
                        amounts([key, *[":".join(map(str, line)) for line in schedule]])
                        values = instalments.summary(schedule)
                        balances([key, *values])
                        stats["instalment_pairs"] += 1
                        stats["instalment_lines"] += values[0]
                        if discrepancy := instalments.observation(values):
                            event = [key, "both", 0, "paired_instalment", discrepancy]
                            finding(event)
                            leads.append(event)
                            flags["paired_instalment"] += 1
                    for label, cn, pt in passages.comparable(
                        sections["cn"], sections["pt"]
                    ):
                        aligned([key, label, cn, pt])
                        stats["aligned_articles"] += 1
                        if delta := passages.substitution(cn, pt):
                            event = [
                                key,
                                "both",
                                0,
                                "paired_passage",
                                passages.observation(label, *delta),
                            ]
                            flags["paired_passage"] += 1
                            finding(event)
                            leads.append(event)
                if bundle:
                    texts[key] = bundle
                    if key in cases:
                        sample = {
                            l: readings.text_only(b)
                            for l, b in bundle.items()
                            if l in sections
                        }
                        if sample:
                            portable[key] = sample

                def entry(lang):
                    if lang not in row:
                        return None
                    r = row[lang]
                    return [
                        r["title"],
                        r["summary"],
                        r["issue"],
                        r["source"],
                        r["state"],
                        r["url"],
                        pdfs.get((key, lang), ""),
                        r.get("listed_source", ""),
                        r.get("locations", []),
                        r.get("contents_url", ""),
                        volumes.get((key, lang), ""),
                        *(
                            [shared_pages[key, lang].display()]
                            if (key, lang) in shared_pages
                            else [r["scan"]]
                            if "scan" in r
                            else [{"date": r["approval_date"]}]
                            if "approval_date" in r
                            else [{"empty": r["no_text"]}]
                            if "no_text" in r
                            else []
                        ),
                    ]

                cat.append(
                    [
                        key,
                        entry("cn"),
                        entry("pt"),
                        batch,
                        statuses.get(key),
                        classify(statuses[key][3]) if key in statuses else "unknown",
                        agreed,
                        schedule,
                        *([approvals[key]] if key in approvals else []),
                    ]
                )
            payload = gz(texts)
            chunksums.append(sha(payload.encode()))
            save(LOCAL / f"{batch}.js", f'window.receive({batch},"{payload}");\n')
            if batch % 10 == 0:
                print("parsed", len(cat), flush=True)
    confirmation_rows = list(confirmations.joined({r[0]: r for r in cat}, annex_tables))
    with writer(RESULTS / "confirmations.tsv.gz", confirmations.FIELDS) as output:
        for item in confirmation_rows:
            output(item)
    stats.update(confirmations.summary(confirmation_rows))
    stats["paired_addresses"] = sum(
        len(langs) == 2 for langs in shared_addresses.values()
    )
    stats["unique_documents"] = len(docs)
    stats["unique_bytes"] = sum(dict((d, n) for n, d in seen.values()).values())
    stats["catalogue_records"] = len(cat) - 1
    stats["rules"] = len(rules())
    stats["basic_articles"] = sum(
        k[1:].isdigit() for k in data["cn"] if k.startswith("a")
    )
    by_id, payload = readings.encode(portable, gz)
    save(readings.PATH, payload)
    stats["reading_records"] = len(by_id)
    stats["reading_editions"] = sum(len(v) for v in portable.values())
    release = dict(
        readings=by_id,
        comparison_day=periods.DAY,
        partial=partial,
        text_chunks=chunksums,
        lists=counts,
        stats=dict(stats),
        indicators=dict(flags),
        lean="4.36.0",
    )
    save(RESULTS / "release.json", json.dumps(release, indent=2, sort_keys=True) + "\n")
    save(
        SITE / "catalogue.js",
        'window.CATALOGUE="'
        + gz(cat)
        + '";\nwindow.CONFIRMATIONS='
        + pack(confirmation_rows)
        + ";\nwindow.REVIEW="
        + pack(leads)
        + ";\n",
    )
    print("Catalogue and text chunks:", counts, len(chunksums), flush=True)
    print(dict(stats), flush=True)
    print("Review candidates:", dict(flags), flush=True)


if __name__ == "__main__":
    run("--partial" in sys.argv)
