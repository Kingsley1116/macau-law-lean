"""Portable Gazette text for the cited examples. Full snapshots remain local."""

import base64
import gzip
import hashlib
import json
from pathlib import Path

from shared import KEYS as SHARED_KEYS

PATH = Path("site/readings.js")
PREFIX = "window.READINGS="

# Case studies and the destinations used in the reader. Also include both
# ends of the special reference reviews (derived when publishing).
STUDIES = frozenset(
    [
        "494",
        "495",
        "1664",
        "1665",
        "1908",
        "1909",
        "2352",
        "2365",
        "2390",
        "2854",
        "3455",
        "3574",
        "3688",
        "4499",
        "5770",
        "6137",
        "9737",
        "9796",
        "6883",
        "8523",
        "8799",
        "8803",
        "10118",
        "10253",
        "10402",
        "10409",
        "10643",
        "10849",
        "12301",
        "12715",
        "14288",
        "17210",
        "17332",
        "17456",
        "17551",
        "17552",
        "17571",
        "18463",
        "19055",
        "19056",
        "19401",
        "20126",
        "20250",
        "20267",
        "25576",
        "28258",
        "28259",
        "28261",
        "28262",
        "28543",
        "28713",
        "29696",
        "29697",
        "31274",
        "32628",
        "34815",
        "36350",
        "36600",
        "38914",
        "38946",
        "38949",
        "39876",
        "41368",
        "41812",
        "41847",
        "43791",
        "44335",
        "44594",
        "45419",
        "45420",
        "45888",
        "46278",
        "46531",
        "46696",
        "47204",
        "47225",
    ]
) | {k for k, _ in SHARED_KEYS}


def text_only(bundle):
    # URLs in the catalogue still point to the originals. Never expose local
    # PDF links to a clone that has no PDF files.
    return [*bundle[:3], ""]


def encode(documents, compress):
    """Reuse a single blob for byte-identical code bodies under two IDs."""
    by_id = {}
    payloads = {}
    for k, editions in documents.items():
        data = compress(editions)
        key = hashlib.sha256(data.encode("ascii")).hexdigest()
        by_id[k] = key
        payloads[key] = data
    return by_id, PREFIX + json.dumps(payloads, separators=(",", ":")) + ";\n"


def load(manifest, path=PATH):
    raw = path.read_text(encoding="utf8")
    if not raw.startswith(PREFIX) or not raw.endswith(";\n"):
        raise ValueError("Invalid readings file")
    payloads = json.loads(raw[len(PREFIX) : -2])
    if set(payloads) != set(manifest["readings"].values()):
        raise ValueError("Reading list mismatch")
    for digest, payload in payloads.items():
        if hashlib.sha256(payload.encode("ascii")).hexdigest() != digest:
            raise ValueError("Reading checksum mismatch")
    return payloads


def decode(payload):
    return json.loads(gzip.decompress(base64.b64decode(payload, validate=True)))
