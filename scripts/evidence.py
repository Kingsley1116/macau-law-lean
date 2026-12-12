"""Recompute release counts from evidence without network access."""

import base64
import csv
import gzip
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import availability
import confirmations
import counterparts
import scopes
import passages
import instalments
import readings
import shared
import scan_checks
import periods
from addresses import article_index, positions
from catalogue import LIST, entries, page_overlap
from codes import adoptions, code_page, paired_body, same_supplement
from targets import inspect, published
from harvest import file
from legacy import common_pdf, linked_pdf, publication, publication_id
from judgments import reviewed as judgment
from readback import basic_blocks, text_chunk
from rules import lean, rules
from status import classify
from pdf_sources import alternative, original
from volumes import volume
from locations import (
    SCAN,
    SCAN_PAGE,
    PRINT_PAGE,
    SCAN_SHA,
    EXTRACTS,
    extract_scan,
    correction,
    cross_series,
    correction_anchor,
    follow,
)

ROOT = Path(".")
RESULTS = Path("results")


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def rows(name, headers=True):
    with gzip.open(name, "rt", encoding="utf8", newline="") as f:
        yield from (csv.DictReader if headers else csv.reader)(f, delimiter="\t")


def derived_tables(stats, index, use_lean):
    """Recompute differences and reciprocal definition edges from saved inputs."""

    def replay(source, arg):
        data = gzip.decompress((RESULTS / source).read_bytes())
        proc = subprocess.run(
            [".lake/build/bin/mocheck", arg],
            input=data,
            stdout=subprocess.PIPE,
            check=True,
        )
        return [tuple(s.split("\t")) for s in proc.stdout.decode().splitlines()]

    source = "comparisons.tsv.gz"
    pairs = []
    seen = set()
    full = one = 0
    for key, kind, cn, pt in rows(RESULTS / source, False):
        assert (
            key in index and (key, kind) not in seen and index[key][1] and index[key][2]
        )
        seen.add((key, kind))
        assert kind in ("self", "basic", "diploma", "time", "rate", "money", "date")
        if "-" in (cn, pt):
            assert cn != pt
            one += 1
            continue
        full += 1
        a, b = set(cn.split(",")), set(pt.split(","))
        assert cn == ",".join(sorted(a)) and pt == ",".join(sorted(b))
        if a != b:
            pairs.append((key, kind, ",".join(sorted(a - b)), ",".join(sorted(b - a))))
    assert full == stats.get("comparisons", 0)
    assert one == stats.get("only_one_side", 0)
    expected = [tuple(x.values()) for x in rows(RESULTS / "paired.tsv.gz")]
    assert pairs == expected
    if use_lean:
        assert replay(source, "--pairs") == expected

    source = "definitions.tsv.gz"
    cycles = []
    edge_count = 0
    for key, lang, *edges in rows(RESULTS / source, False):
        assert key in index and lang in ("cn", "pt")
        edges = [tuple(e.split(":")) for e in edges]
        graph = set(edges)
        assert len(graph) == len(edges)
        edge_count += len(graph)
        for i, j in graph:
            assert int(i) > 0 and int(j) > 0 and i != j
            if i < j and (j, i) in graph:
                cycles.append((key, lang, i, j))
    observed = []
    for r in rows(RESULTS / "review.tsv.gz"):
        if r["kind"] == "cycle":
            a, b = sorted((r["block"], r["observation"].rsplit("@", 1)[1]))
            observed.append((r["id"], r["lang"], a, b))
    assert edge_count == stats.get("definition_edges", 0)
    assert sorted(cycles) == sorted(observed)
    if use_lean:
        assert sorted(replay(source, "--definitions")) == sorted(observed)
    print(
        "Checked comparable sets, single-sided sets, reciprocal pairs:",
        full,
        one,
        len(observed),
    )


def verify_listing(release, originals, index, local):
    """Trace every original page row, including exact overlaps at page seams."""
    counts = Counter()
    overlaps = Counter()
    previous = {}
    paths = {
        (key, lang): list(index[key][1 if lang == "cn" else 2][8])
        for key, lang in originals
    }
    raw_page = None
    prior_row = None
    for row in rows(RESULTS / "listing.tsv.gz"):
        lang, n, line, listed, key, relation = row.values()
        page_no, ordinal = int(n), int(line)
        assert 1 <= ordinal <= 100 and page_no >= 1 and lang in ("cn", "pt")
        if not release["partial"]:
            assert (page_no - 1) * 100 + ordinal == counts[lang] + 1
        counts[lang] += 1
        assert listed.isdigit() or listed == f"{lang}{n}-{line}"
        assert paths[key, lang].pop(0) == [page_no, ordinal]
        if relation == "overlap":
            assert (page_no - 1, 100, key) == previous[lang] and ordinal == 1
            overlaps[lang] += 1
        else:
            assert relation == "listed" and originals.pop((key, lang)) == listed
        if local:
            path = LIST / (lang + n)
            if path != raw_page:
                contents = list(entries(path))
                raw_page = path
            orig = contents[ordinal - 1]
            view = index[key][1 if lang == "cn" else 2]
            assert listed == orig["id"] and view[1:3] == [
                orig["summary"],
                orig["issue"],
            ]
            if relation == "overlap":
                assert page_overlap(prior_row, orig)
            prior_row = orig
        previous[lang] = page_no, ordinal, key
    assert not originals and counts == release["lists"] and not any(paths.values())
    for lang in ("cn", "pt"):
        assert overlaps[lang] == release["stats"].get("overlap_" + lang, 0)
    return overlaps


def check_instalments(index, stats, use_lean):
    n = parts = 0
    inputs = iter(rows(RESULTS / "instalments.tsv.gz", False))
    computed = []
    observations = []
    for key, record in index.items():
        schedule = record[7]
        if not schedule:
            continue
        words = next(inputs)
        assert words[0] == key
        assert [[int(x) for x in word.split(":")] for word in words[1:]] == schedule
        assert schedule[0][0] == 0 and len(schedule) >= 3
        assert all(1900 <= x[0] <= 2099 for x in schedule[1:])
        for offset in (1, 3):
            positions = [row[offset] for row in schedule]
            assert positions == sorted(set(positions)) and min(positions) > 0
            assert all(row[offset + 1] >= 0 for row in schedule)
            assert sum(row[offset + 1] for row in schedule) < 2**53
        summary = instalments.summary(schedule)
        computed.append([key, *map(str, summary)])
        n += 1
        parts += summary[0]
        if hint := instalments.observation(summary):
            observations.append((key, "both", "0", hint))
    assert not next(inputs, None)
    assert computed == [list(row.values()) for row in rows(RESULTS / "balances.tsv.gz")]
    assert observations == [
        (r["id"], r["lang"], r["block"], r["observation"])
        for r in rows(RESULTS / "review.tsv.gz")
        if r["kind"] == "paired_instalment"
    ]
    assert n == stats.get("instalment_pairs", 0) and parts == stats.get(
        "instalment_lines", 0
    )
    if use_lean:
        proc = subprocess.run(
            [".lake/build/bin/mocheck", "--instalments"],
            input=gzip.decompress((RESULTS / "instalments.tsv.gz").read_bytes()),
            stdout=subprocess.PIPE,
            check=True,
        )
        assert [
            row.split("\t") for row in proc.stdout.decode().splitlines()
        ] == computed
    print(
        "Checked paired schedules, instalment lines, differences:",
        n,
        parts,
        len(observations),
    )


def verify_passages(indexes, texts, mentions, stats, use_lean):
    """Trace both sides of every alignment back to the trees and citation stream."""
    observed = iter(rows(RESULTS / "passages.tsv.gz", False))
    n = 0
    differences = []
    for (key, lang), index in indexes.items():
        if lang != "cn" or texts[key] != 2:
            continue
        left = passages.align(index, mentions.get((key, "cn"), []))
        right = passages.align(
            indexes.get((key, "pt"), {}), mentions.get((key, "pt"), [])
        )
        for label, cn, pt in passages.comparable(left, right):
            assert next(observed) == [key, label, cn, pt]
            n += 1
            if diff := passages.substitution(cn, pt):
                differences.append((key, label, *diff))
    assert next(observed, None) is None and n == stats.get("aligned_articles", 0)
    expected = [
        (key, "both", "0", passages.observation(label, a, b))
        for key, label, a, b in differences
    ]
    assert expected == [
        (r["id"], r["lang"], r["block"], r["observation"])
        for r in rows(RESULTS / "review.tsv.gz")
        if r["kind"] == "paired_passage"
    ]
    if use_lean:
        proc = subprocess.run(
            [".lake/build/bin/mocheck", "--passages"],
            input=gzip.decompress((RESULTS / "passages.tsv.gz").read_bytes()),
            stdout=subprocess.PIPE,
            check=True,
        )
        assert [
            tuple(line.split("\t")) for line in proc.stdout.decode().splitlines()
        ] == differences
    print("Checked aligned articles, one changed reference:", n, len(differences))


def verify_addresses(indexes, stats, totals, use_lean, texts):
    """Check all article lookups, preserving citation order and multiplicity."""
    expected = []
    shared = {}
    internal = {}
    inputs = []
    mentions = {}
    for r in rows(RESULTS / "citations.tsv.gz"):
        key, lang, pos, scope, label = r.values()
        totals["explicit" if scope in ("D", "BL") else "mentions"] += 1
        if scope in ("self", "mention") and texts[key] == 2 and (key, lang) in indexes:
            mentions.setdefault((key, lang), []).append((int(pos), label, scope))
        if scope not in ("self", "BL"):
            continue
        dest = key if scope == "self" else "BL"
        hits = positions(indexes.get((dest, lang), {}), label)
        blocks = ",".join(map(str, hits)) or "-"
        state = (
            "outside" if not hits else "uncertain" if len(hits) == 1 else "ambiguous"
        )
        totals["address_" + state] += 1
        totals["lookups_" + scope] += 1
        if len(hits) == 1:
            shared.setdefault((key, scope, label), set()).add(lang)
            if scope == "self":
                internal.setdefault((key, lang), []).append(
                    [int(pos), scope, label, hits[0]]
                )
        inputs.append("\t".join((key, lang, pos, scope, label)))
        expected.append((key, lang, pos, scope, label, dest, blocks, state))
    verify_passages(indexes, texts, mentions, stats, use_lean)
    del mentions
    totals["paired_addresses"] = sum(len(langs) == 2 for langs in shared.values())
    assert [tuple(r.values()) for r in rows(RESULTS / "addresses.tsv.gz")] == expected
    for state in ["outside", "ambiguous", "uncertain"]:
        assert totals["address_" + state] == stats.get("address_" + state, 0)
    if use_lean:
        trees = gzip.decompress((RESULTS / "trees.tsv.gz").read_bytes())
        data = (
            trees
            + b"--references\n"
            + ("\n".join(inputs) + "\n" if inputs else "").encode()
        )
        proc = subprocess.run(
            [".lake/build/bin/mocheck", "--addresses"],
            input=data,
            stdout=subprocess.PIPE,
            check=True,
        )
        assert [
            tuple(x.split("\t")) for x in proc.stdout.decode().splitlines()
        ] == expected
    print(
        "Checked explicit article references, paired unique destinations:",
        len(expected),
        totals["paired_addresses"],
    )
    return internal


def check(use_lean=True, update=False, local=False):
    release = json.loads((RESULTS / "release.json").read_text())
    stats = release["stats"]
    assert not release["partial"] or "--partial" in sys.argv, "partial snapshot"
    assert Path("MacauLaw/RuleBook.lean").read_text() == lean()
    assert stats["rules"] == len(rules()) and stats["basic_articles"] == 145
    raw = Path("site/basic.js").read_text()
    basic = json.loads(raw.split("window.BASIC=")[1].split(";\nwindow.RULES=")[0])
    assert (
        json.loads(raw.split("window.RULES=")[1].split(";\nwindow.INTERNAL=")[0])
        == rules()
    )
    assert [k for k, *_ in basic if re.fullmatch(r"a\d+", k)] == [
        f"a{i}" for i in range(1, 146)
    ]
    assert all(c and p for _, _, _, _, _, c, p, *_ in basic)
    reader = Path("site/catalogue.js").read_text()
    catalogue = reader.split('"', 2)[1]
    confirmation_rows = [
        list(r.values()) for r in rows(RESULTS / "confirmations.tsv.gz")
    ]
    assert (
        json.loads(reader.split("window.CONFIRMATIONS=", 1)[1].split(";\n", 1)[0])
        == confirmation_rows
    )
    leads = json.loads(reader.split("window.REVIEW=", 1)[1].strip().removesuffix(";"))
    cat = json.loads(gzip.decompress(base64.b64decode(catalogue)))
    assert len(cat) == stats["catalogue_records"] + 1
    index = {x[0]: x for x in cat}
    assert len(index) == len(cat)
    payloads = readings.load(release)
    portable = {
        k: readings.decode(payloads[sha]) for k, sha in release["readings"].items()
    }
    cases = (
        readings.STUDIES
        | {r["candidate"] for r in scopes.reviewed().values()}
        | {
            r["id"]
            for r in rows(RESULTS / "addresses.tsv.gz")
            if r["resolution"] in ("outside", "ambiguous")
        }
    )
    expected = {}
    required = {}

    def require(path, sha, size=None):
        path = str(path)
        assert re.fullmatch("[0-9a-f]{64}", sha), path
        if path in required:
            old_sha, old_size = required[path]
            assert old_sha == sha and (None in (size, old_size) or old_size == size), (
                path
            )
            if size is None:
                return
        required[path] = sha, size

    counts = Counter()
    totals = Counter()
    text_langs = Counter()
    volume_urls = {}
    html_texts = Counter()
    joined = {}
    listing_ids = set()
    recovered = {}
    originals = {}
    publications = Counter()
    docs = {}
    approvals = {k: record[8] for k, record in index.items() if len(record) > 8}
    related = set(approvals) | set(approvals.values())
    code_rows = {}
    reviewed, displayed_pages, host_pdfs = {}, {}, {}
    for r in rows("data/editions.tsv.gz"):
        key, lang = r["id"], r["lang"]
        if key in related:
            code_rows[key, lang] = r
        if (key, lang) in shared.KEYS:
            reviewed[key, lang] = r
        e = index[key][1 if lang == "cn" else 2]
        if (
            r["state"] == "stored"
            and not r["source"].lower().endswith(".pdf")
            and r["extraction"] not in ("html", "basic", "encoding")
        ):
            assert e[11:] == [{"empty": r["extraction"]}]
        elif len(e) == 12 and "review" in e[11]:
            assert (
                key.isdigit()
                and r["extraction"] == "html"
                and not e[6]
                and key not in approvals
            )
            review = e[11]["review"]
            candidate = review["url"]
            rule = scan_checks.checks()[scan_checks.key(r), candidate]
            assert rule["decision"] in scan_checks.CONFLICTS
            assert review == dict(
                url=candidate,
                sha256=review["sha256"],
                **scan_checks.location(rule, review["sha256"]),
            )
            if review["sha256"] != "-":
                require(file(candidate), review["sha256"])
            if local:
                record = dict(r, url=e[5])
                assert candidate == alternative(record, original(record))
                assert scan_checks.secondary(record, candidate) == review
            totals["secondary_" + review["scan"]] += 1
        elif len(e) == 12 and ("scan" in e[11] or "start" in e[11]):
            assert not key.isdigit() and key not in approvals
            if "start" in e[11]:
                assert e[10] and e[11]["start"]
        elif len(e) == 12 and "parent" in e[11]:
            assert key not in approvals and not e[6] and r["extraction"] == "html"
            displayed_pages[key, lang] = e[11]
        elif len(e) > 11:
            assert key in approvals and len(e) == 12 and set(e[11]) == {"date"}
        assert lang in ("cn", "pt")
        source_id = r["listing_id"]
        if source_id:
            assert (lang, source_id) not in listing_ids
            listing_ids.add((lang, source_id))
        else:
            assert key.isdigit() and r["state"] == "stored" and not e[8]
            assert index[key][2 if lang == "cn" else 1][8]
            recovered[key, lang] = r
            totals["counterpart_" + lang] += 1
        if entry := publication(r):
            publications[entry] += 1
        if key.startswith(("pdf-", "print-")):
            assert re.fullmatch(lang + r"\d+-\d+", source_id)
            joined.setdefault(key, {})[lang] = r
        elif source_id:
            assert key == source_id
        totals[r["state"]] += 1
        totals["parse_" + r["extraction"]] += 1
        if r["extraction"] == "html":
            html_texts[key] += 1
        assert (lang in portable.get(key, {})) == (
            key in cases and r["extraction"] == "html"
        )
        if r["extraction"] in ("basic", "html", "pdf", "encoding"):
            totals["with_blocks"] += 1
            if r["extraction"] != "pdf":
                text_langs[key] += 1
        if key != "BL" and source_id:
            counts[lang] += 1
            originals[key, lang] = source_id
        assert index[key][1 if lang == "cn" else 2][:6] == [
            r[f] for f in ("title", "summary", "issue", "source", "state", "issue_url")
        ]
        assert (key, lang) not in expected
        expected[key, lang] = [r["state"], r["bytes"], r["sha256"]]
        volume_url = index[key][1 if lang == "cn" else 2][10]
        if volume_url:
            assert r["state"] != "stored" or (len(e) == 12 and "review" in e[11])
            volume_urls[key, lang] = volume_url
        if local:
            listed = index[key][1 if lang == "cn" else 2][7]
            assert (
                extract_scan(dict(r, listed_source=listed))
                or volume(dict(r, scan=e[11] if len(e) == 12 else {}))
            ) == volume_url
        if r["state"] == "stored":
            assert r["source"] and int(r["bytes"]) > 0
            require(file(r["source"]), r["sha256"], int(r["bytes"]))
            docs[r["sha256"]] = int(r["bytes"])
        else:
            assert (
                r["bytes"] == "0" and r["sha256"] == "-" and r["extraction"] == "none"
            )
    totals["paired"] = sum(1 for x in cat if x[1] is not None and x[2] is not None)
    for key, row in joined.items():
        if key.startswith("pdf-"):
            assert key == common_pdf(row["cn"], row["pt"])
            totals["paired_pdf"] += 1
        else:
            entry = publication(row["cn"])
            assert (
                entry and publication(row["pt"]) == entry and publications[entry] == 2
            )
            assert key == publication_id(entry)
            totals["paired_print"] += 1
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
                one, two = index[key][1:3]
                assert len(one) == len(two) == 12 and scan_checks.same_heading(
                    one[11], two[11]
                )
                totals["paired_checked_scans"] += 1
            if entry[0].startswith("number:"):
                totals["paired_issue_number"] += 1
    totals["paired_counterpart"] = len(recovered)
    totals["paired_official"] = sum(
        1 for x in cat if x[0].isdigit() and x[1] and x[2] and x[1][8] and x[2][8]
    )
    if local:
        observed = {
            (x["id"], x["lang"]): x for x in counterparts.recover(counterparts.listed())
        }
        assert observed.keys() == recovered.keys()
        for k, r in recovered.items():
            assert r["issue_url"] == observed[k]["url"]
            assert all(
                r[field] == observed[k][field]
                for field in ("title", "summary", "issue", "source")
            )
    assert (
        totals["paired"]
        == totals["paired_pdf"]
        + totals["paired_print"]
        + totals["paired_official"]
        + totals["paired_counterpart"]
        + 1
    )
    totals["bilingual_text"] = sum(v == 2 for v in text_langs.values())
    assert sum(int(e is not None) for x in cat for e in x[1:3]) == len(expected)
    repeated = verify_listing(release, originals, index, local)
    assert counts + repeated == release["lists"]
    assert (
        len(docs) == stats["unique_documents"]
        and sum(docs.values()) == stats["unique_bytes"]
    )
    status = Counter()
    status_ids = set()
    for r in rows(RESULTS / "status.tsv.gz"):
        key = r["id"]
        assert key in index and key != "BL" and key not in status_ids
        status_ids.add(key)
        assert r["group"] == classify(r["label"]) == index[key][5]
        status["status_" + r["group"]] += 1
        if r["source"]:
            require(file(r["source"]), r["sha256"])
            assert index[key][4] == [
                r[x] for x in ("source", "title", "publication", "label")
            ]
        else:
            assert not index[key][4]
    assert status.total() == stats["catalogue_records"]
    assert release["comparison_day"] == periods.DAY
    periods.check(
        [list(r.values()) for r in rows(RESULTS / "periods.tsv.gz")],
        index,
        stats,
        use_lean,
    )
    assert all(stats[x] == n for x, n in status.items())
    official = set(expected) - {("BL", "cn"), ("BL", "pt")}
    for r in rows(RESULTS / "targets.tsv.gz"):
        k = r["id"], r["lang"]
        official.remove(k)
        assert (r["via"] == "issue-counterpart") == (k in recovered)
        if k in recovered:
            assert index[k[0]][1][6] == index[k[0]][2][6]
            assert (
                r["check"] == "matched"
                and r["source_date"].replace("-", "/") in recovered[k]["issue"]
            )
        totals["target_" + r["check"]] += 1
        assert (r["check"] != "none") == (expected[k][0] == "stored")
        edition = index[k[0]][1 if k[1] == "cn" else 2]
        assert r["contents_url"] == edition[9]
        if r["refresh_url"]:
            assert r["via"] == "refresh"
            require(file(r["refresh_url"]), r["refresh_sha256"])
            totals["html_redirects"] += 1
        if r["via"] in (
            "refresh",
            "reviewed-series",
            "reviewed-notice",
            "reviewed-judgment",
            "correction-anchor",
        ):
            assert edition[3] and edition[4] == "stored"
            row = dict(
                id=k[0],
                lang=k[1],
                title=edition[0],
                summary=edition[1],
                issue=edition[2],
                url=edition[5],
            )
            if local:
                if r["via"] == "refresh":
                    assert follow(r["refresh_url"], row) == edition[3], k
                elif r["via"] == "correction-anchor":
                    assert correction_anchor(row, r["listed_source"]) == edition[3]
                elif r["via"] == "reviewed-judgment":
                    assert judgment(row) == (edition[3], edition[6])
                elif r["via"] == "reviewed-series":
                    assert cross_series(row, r["listed_source"]) == edition[3]
                else:
                    assert correction(row, r["listed_source"]) == edition[3]
        if local and edition[4] == "unlinked" and not edition[7] and not k[0].isdigit():
            candidate = linked_pdf(dict(url=edition[5], lang=k[1], title=edition[0]))
            missing = candidate if candidate and not file(candidate).is_file() else ""
            assert (r["via"] == "missing-issue-pdf") == bool(missing), k
            assert r["unavailable_url"] == missing, k
        if r["via"] == "missing-issue-pdf":
            url = r["unavailable_url"]
            assert not k[0].isdigit() and not edition[3] and edition[4] == "unlinked"
            assert (
                not edition[7]
                and url.startswith("https://images.bo.dsaj.gov.mo/")
                and url.lower().endswith(".pdf")
            )
            totals["missing_issue_pdfs"] += 1
        if r["via"] == "paired-code":
            other = index[k[0]][2 if k[1] == "cn" else 1]
            assert other and other[9] and not edition[9]
            assert not r["unavailable_url"] or r["unavailable_url"] != edition[3]
            totals["paired_code_bodies"] += 1
            if local:
                assert paired_body(other[3], k[1], edition[0], edition[2]) == edition[3]
        if r["contents_url"]:
            require(file(r["contents_url"]), r["contents_sha256"])
            totals["code_contents"] += 1
            if local:
                assert (
                    code_page(
                        dict(
                            lang=k[1],
                            title=edition[0],
                            source=r["contents_url"],
                            state="stored",
                        )
                    )
                    == edition[3]
                )
        if r["check"] == "approval-date":
            assert r["contents_url"] and edition[11:] == [{"date": r["source_date"]}]
            parent = code_rows[approvals[k[0]], k[1]]
            assert same_supplement(code_rows[k], parent, r["source_date"])
            if local:
                assert (
                    published(edition[3], k[1])
                    == r["source_date"]
                    == published(parent["source"], k[1])
                )
                assert inspect(edition[3], k[1], edition[0])[0] == "matched"
        else:
            assert len(edition) == 11 or "date" not in edition[11]
        if r["source_date"]:
            totals["target_dated"] += 1
            if (
                r["check"] != "approval-date"
                and not release["partial"]
                and re.search(r"\d{4}/\d{2}/\d{2}", edition[2])
            ):
                assert r["source_date"].replace("-", "/") in edition[2], k
        scan = None
        if (
            len(edition) == 12
            and "review" not in edition[11]
            and ("scan" in edition[11] or "start" in edition[11])
        ):
            scan = {f: v for f, v in edition[11].items() if f != "start"}
        link = edition[3] or r["listed_source"]
        record = scan_checks.checks().get(
            ((k[1], edition[5], edition[2], edition[0]), link)
        )
        if record and not k[0].isdigit():
            rejected = not edition[3]
            sha = r["listed_sha256"] if rejected else expected[k][2]
            assert scan == scan_checks.location(record, sha)
            totals["scan_" + scan["scan"]] += 1
            assert rejected == (scan["scan"] not in scan_checks.ACCEPTED)
            if rejected:
                assert not edition[6] and r["via"] == "scan-review"
                assert r["issue_problem"] == "scan-" + scan["scan"]
                assert r["observed"] == scan.get("heading", "")
            else:
                assert link == edition[6] and r["check"] == "pdf"
            if local:
                assert (
                    linked_pdf(dict(url=edition[5], lang=k[1], title=edition[0]))
                    == link
                )
        else:
            assert not scan and r["via"] != "scan-review"
        if r["issue_problem"] == "wrong-date":
            assert r["observed"].replace("-", "/") not in edition[2], k
        assert r["listed_source"] == edition[7]
        if r["listed_source"]:
            require(file(r["listed_source"]), r["listed_sha256"])
            assert r["issue_problem"]
            totals["target_conflicts"] += 1
    assert not official
    pdfs, editions = set(), set()
    linked_pdfs = {}
    for r in rows(RESULTS / "pdf.tsv.gz"):
        key = r["id"], r["lang"]
        assert key in expected and key not in editions
        editions.add(key)
        entry = index[key[0]][1 if key[1] == "cn" else 2]
        assert r["via"] in ("issue", "metadata", "document")
        if r["via"] == "issue":
            assert r["unavailable_url"] != r["url"]
            if local:
                record = dict(
                    id=key[0],
                    summary=entry[1],
                    state=entry[4],
                    lang=key[1],
                    title=entry[0],
                    issue=entry[2],
                    source=entry[9] or entry[3],
                    url=entry[5],
                )
                assert original(record) == r["unavailable_url"]
                assert alternative(record, r["unavailable_url"]) == r["url"]
            rule = scan_checks.checks().get(
                ((key[1], entry[5], entry[2], entry[0]), r["url"])
            )
            assert not rule or rule["decision"] not in scan_checks.CONFLICTS
            if r["sha256"] != "-":
                totals["pdf_from_issue"] += 1
        elif r["via"] == "document":
            assert r["url"] == entry[3]
        if r["sha256"] == "-":
            assert r["bytes"] == "0"
            continue
        assert index[key[0]][1 if key[1] == "cn" else 2][6] == r["url"]
        require(file(r["url"]), r["sha256"], int(r["bytes"]))
        linked_pdfs[key] = file(r["url"])
        if key in reviewed:
            host_pdfs[key] = r["sha256"]
        pdfs.add(r["url"])
        totals["pdf_records"] += 1
    assert len(pdfs) == stats["pdfs"]
    assert totals["pdf_records"] == sum(bool(e and e[6]) for x in cat for e in x[1:3])
    assert len(approvals) == stats["codes_with_approval"]
    assert len(set(approvals.values())) == stats["adopting_diplomas"]
    pending = {(k, l) for k in approvals for l in ("cn", "pt")}
    for a in rows(RESULTS / "adoptions.tsv.gz"):
        k, l, parent = a["id"], a["lang"], a["adopting_id"]
        pending.remove((k, l))
        assert approvals[k] == parent and k != parent and (k, l) not in linked_pdfs
        assert index[parent][1][6] == index[parent][2][6] == a["url"]
        assert linked_pdfs[parent, l] == file(a["url"])
        require(file(a["url"]), a["sha256"], int(a["bytes"]))
        linked_pdfs[k, l] = file(a["url"])
    assert not pending
    if local:
        records = (
            (k, l, e[0], e[1], e[3], e[9], e[6])
            for k, record in index.items()
            for l, e in zip(("cn", "pt"), record[1:3])
            if e and e[4] == "stored"
        )
        assert {k: parent for k, parent, pdf in adoptions(records)} == approvals
    shared_pages = shared.references(reviewed, host_pdfs)
    assert {k: v.display() for k, v in shared_pages.items()} == displayed_pages
    assert len(shared_pages) == stats["shared_records"]
    shared_urls = set()
    for r in rows(RESULTS / "shared.tsv.gz"):
        key = r["id"], r["lang"]
        location = shared_pages.pop(key)
        host = location.parent, r["lang"]
        assert key not in linked_pdfs
        assert r["url"] == index[host[0]][1 if host[1] == "cn" else 2][6]
        assert linked_pdfs[host] == file(r["url"]) and r["sha256"] == host_pdfs[host]
        assert (
            r["parent"],
            r["fragment"],
            int(r["page"]),
            r["printed_page"],
        ) == location
        require(file(r["url"]), r["sha256"], int(r["bytes"]))
        shared_urls.add(r["url"])
        linked_pdfs[key] = linked_pdfs[host]
        if local:
            assert not original(reviewed[key]) and original(reviewed[host]) == r["url"]
    assert not shared_pages and len(shared_urls) == stats["shared_pdfs"]
    volumes, extracts = set(), set()
    for r in rows(RESULTS / "volumes.tsv.gz"):
        key = r["id"], r["lang"]
        assert key not in editions and volume_urls.pop(key) == r["url"]
        if r["scope"] == "extract":
            assert r["id"] in EXTRACTS and r["sha256"] == SCAN_SHA
            assert r["page"] == str(SCAN_PAGE)
            assert r["url"] == SCAN + f"#page={SCAN_PAGE}" and r["printed_page"] == str(
                PRINT_PAGE
            )
        else:
            assert r["scope"] == "issue"
            e = index[key[0]][1 if key[1] == "cn" else 2]
            start = scan_checks.start(key[0], r["url"], r["sha256"], key[1])
            assert (e[11].get("start") if len(e) == 12 else None) == start
            assert r["page"] == (str(start["page"]) if start else "")
            assert r["printed_page"] == (start["printed"] if start else "")
            if start:
                totals["volume_starts"] += 1
            totals["volume_links"] += 1
        if r["sha256"] == "-":
            assert r["bytes"] == "0"
            continue
        assert key not in linked_pdfs
        require(file(r["url"]), r["sha256"], int(r["bytes"]))
        linked_pdfs[key] = file(r["url"])
        if r["scope"] == "extract":
            extracts.add(r["url"])
            totals["extract_records"] += 1
        else:
            volumes.add(r["url"])
            totals["volume_records"] += 1
    assert len(extracts) == stats["extracts"]
    assert not volume_urls and len(volumes) == stats["volumes"]
    for r in rows(RESULTS / "indexes.tsv.gz"):
        require(r["path"], r["sha256"], int(r["bytes"]))
        if r["role"] == "issue":
            assert str(file(r["url"])) == r["path"]
    dates = {}
    for rec in rows(RESULTS / "dates.tsv.gz"):
        if rec["scope"] != "host":
            continue
        dates.setdefault((rec["id"], rec["lang"]), []).append(rec["date"])
    confirmed = 0
    for key, record in index.items():
        left, right = dates.get((key, "cn"), []), dates.get((key, "pt"), [])
        if len(left) == 1 and left == right:
            assert record[6] == left[0]
            confirmed += 1
        else:
            assert not record[6]
    assert confirmed == stats.get("paired_dates", 0)
    source = RESULTS / "trees.tsv.gz"
    tree_counts = [0, 0, 0]
    host_indexes = {}
    sequence = (
        (k, lang)
        for k, cn, pt, *_ in cat
        for lang, item in (("cn", cn), ("pt", pt))
        if item
    )
    for key, lang, state, n, sha, *nodes in rows(source, False):
        assert (key, lang) == next(sequence)
        assert expected.pop((key, lang)) == [state, n, sha]
        if lang in portable.get(key, {}):
            lines, refs, headings, token = portable[key][lang]
            assert lines and not token
            assert headings == [
                [int(pos), num]
                for node in nodes
                if node[0] in "AR"
                for _, num, _, pos in [node.split(":")]
            ]
            assert all(0 < pos <= len(lines) for pos, *_ in headings + refs)
        tree_counts[0] += 1
        tree_counts[1] += int(state == "stored")
        tree_counts[2] += len(nodes)
        total = sum(x.startswith("A:") for x in nodes)
        totals["articles"] += total
        groups = sum(x.startswith("R:") for x in nodes)
        totals["range_notes"] += groups
        if total or groups:
            host_indexes[key, lang] = article_index(x.split(":") for x in nodes)
    assert next(sequence, None) is None
    assert not expected and tree_counts == [
        sum(counts.values()) + len(recovered) + 2,
        stats["stored"],
        stats["nodes"],
    ]
    if use_lean:
        with gzip.open(source, "rb") as f:
            p = subprocess.Popen(
                [".lake/build/bin/mocheck"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            while chunk := f.read(1024 * 1024):
                p.stdin.write(chunk)
            p.stdin.close()
            actual = list(map(int, p.stdout.read().split()))
            assert p.wait() == 0 and actual == tree_counts
    internal = verify_addresses(host_indexes, stats, totals, use_lean, html_texts)
    del host_indexes
    derived_tables(stats, index, use_lean)
    check_instalments(index, stats, use_lean)
    indicators = Counter(r["kind"] for r in rows(RESULTS / "review.tsv.gz"))
    indicators.update("paired_" + r["kind"] for r in rows(RESULTS / "paired.tsv.gz"))
    assert indicators == release["indicators"]
    summaries = Counter(
        (r["id"], r["lang"], int(r["block"]), r["kind"], r["observation"])
        for r in rows(RESULTS / "review.tsv.gz")
    )
    for r in rows(RESULTS / "paired.tsv.gz"):
        value = (
            r["cn_only"].replace(",", ", ") + " / " + r["pt_only"].replace(",", ", ")
        )
        summaries[(r["id"], "both", 0, "paired_" + r["kind"], value)] += 1
    assert Counter(map(tuple, leads)) == summaries
    hashes = release["text_chunks"]
    assert len(hashes) == (len(cat) + 199) // 200
    assert all(r[3] == i // 200 for i, r in enumerate(cat))
    assert len(portable) == stats["reading_records"]
    assert sum(map(len, portable.values())) == stats["reading_editions"]
    assert portable.keys() <= index.keys()
    annex_tables = {} if local else None
    if local:
        for i in range(len(hashes)):
            content = text_chunk(i, release)
            assert all(index[k][3] == i for k in content)
            for k, record in content.items():
                if html_texts[k] == 2:
                    assert (
                        instalments.paired(
                            index[k][1][0], record["cn"][0], record["pt"][0]
                        )
                        == index[k][7]
                    )
                else:
                    assert not index[k][7]
                for lang, (lines, citations, articles, token) in record.items():
                    if lang in portable.get(k, {}):
                        assert portable[k][lang] == readings.text_only(record[lang])
                    if k in confirmations.LAWS:
                        annex_tables[k, lang] = confirmations.table(
                            lines, lang, confirmations.LAWS[k][1]
                        )
                    assert [
                        ref for ref in citations if ref[1] == "self"
                    ] == internal.pop((k, lang), [])
                    if k == "BL":
                        assert lines == basic_blocks(
                            lang, release, check_file=not update
                        )
                    if token:
                        raw = linked_pdfs.pop((k, lang))
                        assert raw.name == token and (
                            Path("site/local/pdf") / token[:2] / (token + ".pdf")
                        ).samefile(raw)
                    entry = index[k][1 if lang == "cn" else 2]
                    if entry[4] != "stored":
                        assert (
                            entry[10] and token and not (lines or citations or articles)
                        )
                    assert all(
                        0 < pos <= len(lines) for pos, *_ in citations + articles
                    )

        assert not linked_pdfs and not internal
    for k, n in totals.items():
        assert stats.get(k, 0) == n, (k, stats.get(k), n)
    confirmations.audit(index, confirmation_rows, stats, use_lean, annex_tables)
    scopes.review(rows, release, index, update, local)
    availability.check(index, release, update)
    artifacts = [
        str(scopes.INPUT),
        str(scan_checks.INPUT),
        str(scan_checks.STARTS),
        str(scopes.OUTPUT),
        str(availability.PATH),
        str(readings.PATH),
        "data/editions.tsv.gz",
        "data/rules.psv",
        "site/basic.js",
        "site/catalogue.js",
        *map(str, sorted(RESULTS.glob("*.tsv.gz"))),
    ]
    if local:
        assert (RESULTS / "roundtrip.tsv").exists() and not release["partial"]
    if not release["partial"] and (RESULTS / "roundtrip.tsv").exists():
        hashed = {}
        names = set()
        with open(RESULTS / "roundtrip.tsv") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                assert r["path"] not in names
                names.add(r["path"])
                path, sha, size, module = (
                    r["path"],
                    r["sha256"],
                    int(r["bytes"]),
                    r["module_sha256"],
                )
                assert re.fullmatch(
                    r"\.cache/(list/(cn|pt)[0-9]+|files/[0-9a-f]{2}/[0-9a-f]{64})", path
                )
                assert re.fullmatch("[a-f0-9]{64}", sha) and size > 0
                assert re.fullmatch("[a-f0-9]{64}", module)
                if path in required:
                    wanted, length = required.pop(path)
                    assert sha == wanted and length in (None, size), path
                assert hashed.get(sha, (size, module)) == (size, module)
                if local:
                    assert (
                        Path(path).stat().st_size == size and digest(Path(path)) == sha
                    ), path
                    if sha not in hashed:
                        assert (
                            digest(Path(".cache/texts") / (sha + ".lean")) == module
                        ), sha
                hashed[sha] = (size, module)
        assert not required, list(required)[:3]
        facts = dict(
            files=len(names),
            unique=len(hashed),
            bytes=sum(v[0] for v in hashed.values()),
        )
        if update:
            release["roundtrip"] = facts
        else:
            assert release["roundtrip"] == facts
        artifacts.append("results/roundtrip.tsv")
    sums = {name: digest(Path(name)) for name in artifacts}
    if update:
        release["sha256"] = sums
        (RESULTS / "release.json").write_text(
            json.dumps(release, indent=2, sort_keys=True) + "\n"
        )
        Path("site/release.js").write_text(
            "window.RELEASE=" + json.dumps(release, sort_keys=True) + ";\n"
        )
    assert release["sha256"] == sums
    assert (
        json.loads(
            Path("site/release.js")
            .read_text()
            .removeprefix("window.RELEASE=")
            .strip()
            .removesuffix(";")
        )
        == release
    )
    print("Checked editions, stored sources, structure nodes:", *tree_counts)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    check("--offline" not in sys.argv, "--update" in sys.argv, "--local" in sys.argv)
