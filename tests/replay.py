"""Execute the real release path in isolation with two one-entry listings.

Requires the original local Basic Law, a verified toolchain and Python venv.
No network calls. Reuses only ignored caches, never the active release.
"""

import shutil, subprocess, sys, tempfile, json
from pathlib import Path

here = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(here / "scripts"))
from catalogue import entries
from harvest import BASIC, file


def run():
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
                    "local", "__pycache__", "catalogue.js", "release.js"
                ),
            )
        (wd / "data").mkdir()
        shutil.copy(here / "data/rules.psv", wd / "data")
        for folder in ("env", "lean"):
            (wd / ".cache").mkdir(exist_ok=True)
            (wd / ".cache" / folder).symlink_to(here / ".cache" / folder)
        src = wd / "snapshot"
        for name in ("list", "resolved", "status", "pdf", "files"):
            (src / name).mkdir(parents=True)
        for l, u in BASIC.items():
            dst = src / file(u).relative_to(".cache")
            dst.parent.mkdir(exist_ok=True)
            shutil.copy(file(u), dst)
            page = src / "list" / (l + "1")
            page.write_text(f"""Total: 1<Text>-</Text>1<Text>/</Text>1
                <td class="col-md-9"><a href="/{l}/bo/a/link/9999">Fixture</a></td>
                <td class="r">1999</td>""")
            row = next(entries(page))
            row.update(source="", state="unresolved")
            (src / "resolved" / page.name).write_text(json.dumps([row]))
            for dest in ("pdf", "status"):
                (src / dest / page.name).write_text("{}")
        subprocess.run(
            ["scripts/current.sh", "--from", str(src), "--roundtrip"],
            cwd=wd,
            check=True,
        )
        release = json.loads((wd / "results/release.json").read_text())
        assert release["roundtrip"]["files"] == 4
        assert release["lists"] == {"pt": 1, "cn": 1}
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
