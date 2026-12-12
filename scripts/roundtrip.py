"""Recover the public byte streams with Lean and verify every returned range."""

import hashlib, subprocess, os, sys, tempfile, time
from pathlib import Path
from harvest import BASIC, file, LIST

ROOT = Path(".cache/texts")
LEAN = Path(".cache/lean/bin/lean")
CHUNK = 4 * 1024**2
HEADER = "import MacauLaw.SourceText\n"
TRANSLATE = {i: 256 + i for i in range(256)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def code(raw, sha):
    mapped = raw.decode("latin1").translate(TRANSLATE)
    chunks = ",\n".join(
        '"' + mapped[i : i + 16384] + '"' for i in range(0, len(mapped), 16384)
    )
    return f'def doc{sha} : MacauLaw.SourceText := ⟨"{sha}", {len(raw)}, #[{chunks}]⟩\n'


def batches(paths):
    batch = []
    size = 0
    for path in paths:
        n = path.stat().st_size
        if batch and (size + n > CHUNK or len(batch) >= 64):
            yield batch
            batch = []
            size = 0
        batch.append(path)
        size += n
    if batch:
        yield batch


def compile_and_compare(docs):
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        batch = Path(tmp) / "Batch.lean"
        batch.write_text(
            HEADER
            + "".join(body for raw, body in docs.values())
            + "def main : IO Unit := MacauLaw.exportTexts #["
            + ",".join("doc" + s for s in docs)
            + "]\n"
        )
        result = subprocess.run(
            [LEAN, "--run", batch],
            capture_output=True,
            env={
                **os.environ,
                "LEAN_PATH": str(Path(".lake/build/lib/lean").resolve()),
            },
        )
        if result.returncode:
            raise RuntimeError((result.stderr + result.stdout)[:1000])
        pos = 0
        for name, (raw, body) in docs.items():
            end = pos + len(raw)
            restored = result.stdout[pos:end]
            if digest(restored) != digest(raw) or raw != restored:
                raise ValueError((name, pos, result.stdout[:80]))
            pos = end
        if pos != len(result.stdout):
            raise ValueError("trailing bytes")
        return result.stdout


def verify_large(path):
    # Verify parts separately to bound Lean's parser memory. The module retains
    # ordered declarations and the hash of the original unsplit document.
    sha = file_sha(path)
    dest = ROOT / (sha + ".lean")
    tmp = dest.with_suffix(".part")
    h = hashlib.sha256()
    with tmp.open("w") as f, path.open("rb") as src:
        f.write(HEADER)
        n = 0
        while raw := src.read(CHUNK):
            name = f"{sha}_{n}"
            body = code(raw, name).replace('"' + name + '"', '"' + digest(raw) + '"', 1)
            h.update(compile_and_compare({name: (raw, body)}))
            f.write(body)
            n += 1
    if h.hexdigest() != sha:
        raise ValueError(path)
    tmp.replace(dest)
    return sha, path.stat().st_size, file_sha(dest)


def verify(paths):
    docs = {}
    for path in paths:
        if path.stat().st_size > CHUNK:
            yield verify_large(path)
            continue
        raw = path.read_bytes()
        sha = digest(raw)
        docs[sha] = (raw, code(raw, sha))
    if not docs:
        return
    compile_and_compare(docs)
    for sha, (raw, body) in docs.items():
        path = ROOT / (sha + ".lean")
        path.write_text(HEADER + body)
        yield sha, len(raw), file_sha(path)


def inputs():
    paths = set(LIST.glob("[cp]*[0-9]"))
    paths.update(file(u) for u in BASIC.values())
    paths.update(
        p
        for p in Path(".cache/files").glob("*/*")
        if len(p.name) == 64 and not p.suffix
    )
    return sorted(paths)


def run(watch=False, force=False):
    ROOT.mkdir(exist_ok=True, parents=True)
    log = ROOT / "pass.tsv"
    stamp = digest(
        Path("MacauLaw/SourceText.lean").read_bytes()
        + Path(__file__).read_bytes()
        + Path("lean-toolchain").read_bytes()
    )
    seen = {}
    if log.exists() and not force:
        for row in log.read_text().splitlines():
            fields = row.split("\t")
            if len(fields) != 4:
                continue
            sha, n, module, stamp0 = fields
            path = ROOT / (sha + ".lean")
            if stamp == stamp0 and path.exists() and file_sha(path) == module:
                seen[sha] = (n, module)
    checked = {}
    while True:
        pending = {}
        for p in inputs():
            if p in checked:
                continue
            sha = file_sha(p)
            checked[p] = sha
            if sha not in seen:
                pending[sha] = p
        for batch in batches(pending.values()):
            with log.open("a") as f:
                for sha, n, module in verify(batch):
                    print(sha, n, module, stamp, file=f, sep="\t", flush=True)
                    seen[sha] = (n, module)
            print("verified", len(seen), flush=True)
        if not watch or (Path(".cache/harvest.done").exists() and not pending):
            break
        time.sleep(25)
    output = Path("results/roundtrip.tsv")
    with output.open("w") as f:
        print("path", "sha256", "bytes", "module_sha256", sep="\t", file=f)
        for p in inputs():
            sha = file_sha(p)
            print(p, sha, *seen[sha], sep="\t", file=f)


if __name__ == "__main__":
    run("--watch" in sys.argv, "--recheck" in sys.argv)
