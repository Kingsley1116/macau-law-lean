"""Execute the real release path in isolation with two small test listings.

Requires the original local Basic Law, a verified toolchain and Python venv.
No network calls. Reuses only ignored caches, never the active release.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(here / "scripts"))
from catalogue import entries
from harvest import BASIC, file


def run():
    # current.sh would otherwise try to install missing prerequisites online.
    for tool in ("lean/bin/lake", "lean/bin/lean", "env/bin/python"):
        if not os.access(here / ".cache" / tool, os.X_OK):
            raise SystemExit(f"Offline replay test requires .cache/{tool}")
    subprocess.run(
        [here / ".cache/env/bin/python", "-c", "import requests, lxml.html"], check=True
    )
    with tempfile.TemporaryDirectory(dir=here / ".cache") as tmp:
        wd = Path(tmp)
        for f in [
            "MacauLaw.lean",
            "CheckProvisions.lean",
            "Export.lean",
            "lakefile.toml",
            "lake-manifest.json",
            "lean-toolchain",
        ]:
            shutil.copy(here / f, wd / f)
        for p in ["scripts", "tests", "MacauLaw", "site"]:
            shutil.copytree(
                here / p,
                wd / p,
                ignore=shutil.ignore_patterns(
                    "local", "__pycache__", "catalogue.js", "release.js", "readings.js"
                ),
            )
        (wd / "data").mkdir()
        for name in (
            "rules.psv",
            "scope-checks.tsv",
            "scan-checks.tsv",
            "issue-pages.tsv",
        ):
            shutil.copy(here / "data" / name, wd / "data")
        for folder in ("env", "lean"):
            (wd / ".cache").mkdir(exist_ok=True)
            (wd / ".cache" / folder).symlink_to(here / ".cache" / folder)
        src = wd / "snapshot"
        for name in ("list", "resolved", "status", "pdf", "files"):
            (src / name).mkdir(parents=True)
        supplemental = "https://images.bo.dsaj.gov.mo/bo/ii/99/50/bo-ii-50-sup4-99.pdf"
        extra = set()
        for l, u in BASIC.items():
            dst = src / file(u).relative_to(".cache")
            dst.parent.mkdir(exist_ok=True)
            shutil.copy(file(u), dst)
            page = src / "list" / (l + "1")
            lang = "_cn" if l == "cn" else ""
            issue = f"https://bo.dsaj.gov.mo/bo/ii/99/50/bo50{lang}.asp"
            title = "第30/SACTC/99號批示" if l == "cn" else "Despacho n.º 30/SACTC/99"
            other = "第29/DIR/99號批示" if l == "cn" else "Despacho n.º 29/DIR/99"
            stamp = (
                "《公報》第50期, 第二組, 副4刊, 1999/12/17"
                if l == "cn"
                else "B.O. n.º: 50, II Série, Sup.4, 1999/12/17"
            )
            if file(supplemental).exists() and file(issue).exists():
                for url in (issue, supplemental):
                    path = src / file(url).relative_to(".cache")
                    path.parent.mkdir(exist_ok=True)
                    shutil.copyfile(file(url), path)
                    extra.add(url)
            page.write_text(f"""Total: 3<Text>-</Text>1<Text>/</Text>1
                <td class="col-md-9"><a href="/{l}/bo/a/link/9999">Fixture</a></td>
                <td class="r">1999</td>
                <td class="col-md-9">{title}, A</td>
                <td class="r"><a href="{issue}">1999/12/17</a></td>
                <td class="col-md-9">{other}, B</td>
                <td class="r"><a href="{issue}#sup4">{stamp}</a></td>""")
            rows = list(entries(page))
            rows[2]["url"] = issue
            for row in rows:
                row.update(source="", state="unresolved")
            pdf = "https://images.bo.dsaj.gov.mo/bo/ii/99/50/sactc-30-99.pdf"
            metadata = {}
            if file(pdf).exists():
                doc = src / file(pdf).relative_to(".cache")
                doc.parent.mkdir(exist_ok=True)
                shutil.copy(file(pdf), doc)
                rows[1].update(source=pdf, state="stored", via="issue-pdf")
                metadata[rows[1]["id"]] = [pdf, True]
            (src / "resolved" / page.name).write_text(json.dumps(rows))
            (src / "pdf" / page.name).write_text(json.dumps(metadata))
            (src / "status" / page.name).write_text("{}")
        subprocess.run(
            ["scripts/current.sh", "--from", str(src), "--roundtrip"],
            cwd=wd,
            check=True,
        )
        release = json.loads((wd / "results/release.json").read_text())
        assert release["roundtrip"]["files"] == 4 + int(bool(metadata)) + len(extra)
        assert release["lists"] == {"pt": 3, "cn": 3}
        if len(extra) == 3:
            assert (
                release["stats"]["volumes"] == 1
                and release["stats"]["volume_records"] == 2
            )
            checked = subprocess.check_output(
                [sys.executable, "scripts/lookup.py", "cn1-3", "--verify"],
                cwd=wd,
                text=True,
            )
            assert (
                checked.count("Whole issue or supplement") == 2
                and checked.count("SHA-256 OK") == 2
            )
        assert release["stats"]["paired_print"] == 2 - int(bool(metadata))
        assert release["stats"].get("paired_pdf", 0) == int(bool(metadata))
        recheck = [sys.executable, "scripts/replay.py", ".cache"]
        subprocess.run(recheck, cwd=wd, check=True)
        offline = recheck + ["--offline"]
        subprocess.run(offline, cwd=wd, check=True)

        def rejects(reason):
            result = subprocess.run(offline, cwd=wd, capture_output=True, check=False)
            assert result.returncode != 0 and reason in result.stderr, result.stderr

        browser = wd / "site/release.js"
        original = browser.read_bytes()
        browser.write_text("window.RELEASE={};\n")
        rejects(b"site/release.js")
        browser.write_bytes(original)
        unexpected = wd / file("https://bo.dsaj.gov.mo/bo/extra.asp")
        unexpected.parent.mkdir(exist_ok=True)
        unexpected.write_bytes(b"extra source")
        rejects(b"Round-trip inputs differ")
        unexpected.unlink()
        # Modifying derived input metadata must not overwrite the checked-in evidence.
        resolved = wd / ".cache/resolved/cn1"
        original = resolved.read_bytes()
        modified = json.loads(original)
        modified[0]["title"] = "Stale"
        resolved.write_text(json.dumps(modified))
        rejects(b"Snapshot differs")
        assert json.loads((wd / "results/release.json").read_text()) == release
        resolved.write_bytes(original)
        pdf_index = wd / ".cache/pdf/cn1"
        original = pdf_index.read_bytes()
        pdf_index.write_text(
            '{"9999": ["https://images.bo.dsaj.gov.mo/bo/wrong.pdf", false]}'
        )
        rejects(b"outdated original PDF")
        pdf_index.unlink()
        rejects(b"missing metadata partition")
        pdf_index.write_bytes(original)
        verify = [sys.executable, "scripts/evidence.py", "--offline", "--local"]
        subprocess.run(verify, cwd=wd, check=True)
        lookup = [
            sys.executable,
            "scripts/lookup.py",
            "BL",
            "--article",
            "46",
            "--text",
            "--verify",
        ]
        output = subprocess.check_output(lookup, cwd=wd, text=True)
        assert (
            output.count("SHA-256 OK") == 2
            and "第四十六條" in output
            and "Artigo 46.º" in output
        )
        assert "第四十七條" not in output and "Artigo 47.º" not in output
        basic = wd / file(BASIC["cn"])
        import hashlib

        module = (
            wd
            / ".cache/texts"
            / (hashlib.sha256(basic.read_bytes()).hexdigest() + ".lean")
        )
        for target in [
            wd / ".cache/list/cn1",
            basic,
            wd / "site/local/0.js",
            module,
        ]:
            original = target.read_bytes()
            target.write_bytes(original + b" ")
            assert (
                subprocess.run(verify, cwd=wd, stderr=subprocess.DEVNULL).returncode
                != 0
            ), target
            if target in [module, basic]:
                assert (
                    subprocess.run(lookup, cwd=wd, capture_output=True).returncode != 0
                )
            target.write_bytes(original)
        # Corruption must make an offline audit fail.
        with (wd / "site/catalogue.js").open("a") as f:
            f.write("  ")
        assert (
            subprocess.run(
                [sys.executable, "scripts/evidence.py", "--offline"],
                cwd=wd,
                stderr=subprocess.DEVNULL,
            ).returncode
            != 0
        )
        print("Offline replay and evidence tamper test passed.")


if __name__ == "__main__":
    run()
