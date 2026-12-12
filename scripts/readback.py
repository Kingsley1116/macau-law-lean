"""Read selected release records offline, without executing any site JavaScript."""

import base64
import csv
import gzip
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urldefrag

import readings
from addresses import includes


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def release():
    return json.loads(Path("results/release.json").read_text())


def checked(path, manifest):
    path = Path(path)
    if digest(path) != manifest["sha256"].get(str(path)):
        raise ValueError(f"Release checksum mismatch: {path}")
    return path


def raw_path(url):
    name = hashlib.sha256(urldefrag(url).url.encode()).hexdigest()
    return Path(".cache/files") / name[:2] / name


def assets(rows, verify):
    """Map each saved edition and linked original PDF to its Lean module."""
    manifest = release()
    checked("data/editions.tsv.gz", manifest)
    wanted = {(r["id"], r["lang"]): [] for r in rows}
    for r in rows:
        if r["state"] == "stored":
            wanted[r["id"], r["lang"]].append(
                (r["source"], r["sha256"], r["bytes"], "Stored source")
            )
    for table in (
        "results/pdf.tsv.gz",
        "results/volumes.tsv.gz",
        "results/adoptions.tsv.gz",
        "results/shared.tsv.gz",
    ):
        with gzip.open(checked(table, manifest), "rt", newline="") as stream:
            for r in csv.DictReader(stream, delimiter="\t"):
                key = r["id"], r["lang"]
                if key not in wanted or r["sha256"] == "-":
                    continue
                pdf = (r["url"], r["sha256"], r["bytes"])
                if any(item[:3] == pdf for item in wanted[key]):
                    continue
                if parent := r.get("adopting_id"):
                    kind = f"Adopting instrument PDF (#{parent})"
                elif parent := r.get("parent"):
                    kind = f"Shared publication PDF (#{parent}, printed page {r['printed_page']})"
                    pdf = (r["url"] + "#page=" + r["page"], *pdf[1:])
                elif r.get("scope") == "extract":
                    kind = f"Reviewed extract (printed page {r['printed_page']}, not the full instrument)"
                elif r.get("scope") == "issue":
                    if r.get("page"):
                        kind = f"Whole issue, heading on printed page {r['printed_page']}"
                        pdf = (r["url"] + "#page=" + r["page"], *pdf[1:])
                    else:
                        kind = "Whole issue or supplement (no item-level match)"
                else:
                    kind = "PDF"
                wanted[key].append((*pdf, kind))
    paths = {str(raw_path(url)) for group in wanted.values() for url, *_ in group}
    proofs = {}
    if "roundtrip" in manifest:
        with checked("results/roundtrip.tsv", manifest).open(newline="") as stream:
            for r in csv.DictReader(stream, delimiter="\t"):
                if r["path"] in paths:
                    proofs[r["path"]] = r
    elif verify:
        raise ValueError("No Lean round-trip evidence in this release")
    result = {}
    verified = set()
    for key, group in wanted.items():
        if not group and verify:
            raise ValueError(f"No stored document for {key}")
        result[key] = []
        for url, sha, size, kind in group:
            raw = raw_path(url)
            module = Path(".cache/texts") / (sha + ".lean")
            proof = proofs.get(str(raw))
            if "roundtrip" in manifest and (
                proof is None
                or proof["sha256"] != sha
                or proof["bytes"] != size
                or not re.fullmatch("[0-9a-f]{64}", sha)
            ):
                raise ValueError(f"Missing or conflicting round-trip record for {url}")
            if verify and raw not in verified:
                if raw.stat().st_size != int(size) or digest(raw) != sha:
                    raise ValueError(f"Source checksum mismatch: {raw}")
                if digest(module) != proof["module_sha256"]:
                    raise ValueError(f"Lean module checksum mismatch: {module}")
                verified.add(raw)
            result[key].append((url, raw, module if proof else None, kind))
    return result


def basic_blocks(lang, manifest, check_file=True):
    path = Path("site/basic.js")
    if check_file:
        checked(path, manifest)
    data = path.read_text()
    rows = json.loads(data.split("window.BASIC=")[1].split(";\nwindow.RULES=")[0])
    offset = int(lang == "pt")
    blocks = []
    for r in rows:
        if re.fullmatch("a[0-9]+", r[0]):
            blocks.append(r[3 + offset])
            blocks.extend(r[5 + offset].splitlines())
    return blocks


def text_chunk(i, manifest):
    path = Path("site/local") / f"{i}.js"
    if not path.is_file():
        raise ValueError(
            f"{path} is missing. Generate the local reader with scripts/current.sh"
        )
    payload = (
        path.read_text().removeprefix(f'window.receive({i},"').removesuffix('");\n')
    )
    if hashlib.sha256(payload.encode()).hexdigest() != manifest["text_chunks"][i]:
        raise ValueError(f"Text checksum mismatch: {path}")
    return json.loads(gzip.decompress(base64.b64decode(payload, validate=True)))


def selected_text(rows, article):
    """Include all hits up to the next article, section, chapter, book or annex."""
    manifest = release()
    checked("data/editions.tsv.gz", manifest)
    requested = {(r["id"], r["lang"]) for r in rows}
    result = {}
    contents = {}
    included = {}
    payloads = None
    with gzip.open(checked("results/trees.tsv.gz", manifest), "rt") as stream:
        i = -1
        previous = None
        for line in stream:
            key, lang, _, _, _, *nodes = line.rstrip("\n").split("\t")
            if previous != key:
                i += 1
                previous = key
            if (key, lang) not in requested:
                continue
            if key == "BL":
                blocks = basic_blocks(lang, manifest)
            elif (
                key in manifest.get("readings", {})
                and not (Path("site/local") / f"{i // 200}.js").exists()
            ):
                if payloads is None:
                    payloads = readings.load(manifest, checked(readings.PATH, manifest))
                if key not in included:
                    included[key] = readings.decode(payloads[manifest["readings"][key]])
                doc = included[key].get(lang)
                blocks = doc[0] if doc else []
            else:
                if i // 200 not in contents:
                    contents.clear()
                    contents[i // 200] = text_chunk(i // 200, manifest)
                doc = contents[i // 200].get(key, {}).get(lang)
                blocks = doc[0] if doc else []
            if article:
                points = [n.split(":") for n in nodes if n[0] in "XBTCSUAR"]
                starts = [int(n[-1]) for n in points] + [len(blocks) + 1]
                positions = (
                    pos
                    for j, n in enumerate(points)
                    if n[0] in "AR" and includes(n[1], article)
                    for pos in range(
                        starts[j],
                        min(starts[j] + 2, starts[j + 1])
                        if n[0] == "R"
                        else starts[j + 1],
                    )
                )
            else:
                positions = range(1, len(blocks) + 1)
            result[key, lang] = [(p, blocks[p - 1]) for p in positions]
            if len(result) == len(requested):
                break
    if set(result) != requested:
        raise ValueError("Edition keys do not match the structure index")
    return result
