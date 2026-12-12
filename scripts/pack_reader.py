"""Bundle a Git revision with all its verified reader text, excluding raw PDFs."""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


def add_text(output, prefix, folder, hashes, timestamp):
    for i, expected in enumerate(hashes):
        path = folder / f"{i}.js"
        data = path.read_bytes()
        start, end = f'window.receive({i},"'.encode(), b'");\n'
        payload = data[len(start) : -len(end)]
        if (
            not data.startswith(start)
            or not data.endswith(end)
            or hashlib.sha256(payload).hexdigest() != expected
        ):
            raise ValueError(f"Text checksum mismatch: {path}")
        entry = ZipInfo(f"{prefix}site/local/{path.name}", timestamp)
        entry.external_attr = 0o100644 << 16
        output.writestr(entry, data, compress_type=ZIP_DEFLATED)


def bundle(source, dest, prefix, folder):
    """Read the release from Git so a stale working copy cannot redefine hashes."""
    with ZipFile(source) as project, ZipFile(dest, "w") as output:
        release = json.loads(project.read(prefix + "results/release.json"))
        if release["partial"] or not release["text_chunks"]:
            raise ValueError("A complete catalogue with text chunks is required.")
        browser = (
            "window.RELEASE=" + json.dumps(release, sort_keys=True) + ";\n"
        ).encode()
        if project.read(prefix + "site/release.js") != browser:
            raise ValueError("Browser release does not match the catalogue.")
        output.comment = project.comment
        index = prefix + "site/index.html"
        timestamp = project.getinfo(index).date_time
        for member in project.infolist():
            name = member.filename.removeprefix(prefix)
            if name.startswith("site/local/"):
                raise ValueError(f"Unexpected local resource in Git: {name}")
            data = project.read(member)
            if (
                name in release["sha256"]
                and hashlib.sha256(data).hexdigest() != release["sha256"][name]
            ):
                raise ValueError(f"Release checksum mismatch: {name}")
            if member.filename == index:
                if data.count(b"<html ") != 1:
                    raise ValueError("Cannot mark the reader as a text-only edition.")
                data = data.replace(b"<html ", b"<html data-text-only ", 1)
            output.writestr(member, data)
        if not set(release["sha256"]) <= {
            n.removeprefix(prefix) for n in project.namelist()
        }:
            raise ValueError("Missing release artifacts in Git.")
        add_text(output, prefix, folder, release["text_chunks"], timestamp)


def main():
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    name = "macau-law-reader-" + revision[:7]
    cache = ROOT / ".cache"
    cache.mkdir(exist_ok=True)
    target = cache / (name + ".zip")
    with tempfile.TemporaryDirectory(dir=cache) as directory:
        source, dest = Path(directory) / "git.zip", Path(directory) / target.name
        subprocess.run(
            [
                "git",
                "archive",
                "--format=zip",
                f"--prefix={name}/",
                "-o",
                str(source),
                revision,
            ],
            cwd=ROOT,
            check=True,
        )
        bundle(source, dest, name + "/", ROOT / "site/local")
        with dest.open("rb") as stream:
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        dest.replace(target)
    line = f"{checksum}  {target.relative_to(ROOT)}"
    target.with_suffix(".zip.sha256").write_text(line + "\n")
    print(line)


if __name__ == "__main__":
    main()
