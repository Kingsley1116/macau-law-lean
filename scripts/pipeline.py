"""Run a single refresh. Each stage consumes only atomically renamed files."""

import signal
import subprocess
import sys
import time
from pathlib import Path

cache = Path(".cache")
jobs = {}
commands = {
    "catalogue": ["catalogue.py"],
    "pages": ["harvest.py", "--watch"],
    "redirects": ["fallback.py", "--watch"],
    "pdf": ["pdf_sources.py", "--watch"],
    "status": ["status.py", "--watch"],
    "proofs": ["roundtrip.py", "--watch"]
    + (["--recheck"] if "--recheck" in sys.argv else []),
}


def start(name):
    print("Starting", name, flush=True)
    with (cache / (name + ".log")).open("a") as out:
        jobs[name] = subprocess.Popen(
            [sys.executable, "scripts/" + commands[name][0], *commands[name][1:]],
            stdout=out,
            stderr=subprocess.STDOUT,
        )


def finish(*names):
    while True:
        for job, p in jobs.items():
            code = p.poll()
            if code:
                raise RuntimeError(f"{job} stopped ({code}). See .cache/{job}.log")
        if all(jobs[name].poll() == 0 for name in names):
            break
        time.sleep(2)
    print("Finished", *names, flush=True)


def run():
    for name in ["list/complete", "resolve.done", "harvest.done"]:
        (cache / name).unlink(missing_ok=True)
    try:
        for name in ("catalogue", "pages", "pdf", "status"):
            start(name)
        if "--roundtrip" in sys.argv:
            start("proofs")
        finish("catalogue")
        (cache / "list/complete").touch()
        start("redirects")
        finish("pages", "redirects")
        for name in ("locations.py", "codes.py", "counterparts.py"):
            subprocess.run([sys.executable, "scripts/" + name], check=True)
        (cache / "resolve.done").touch()
        finish("pdf", "status")
        # A redirect can add a page after a PDF worker has enumerated its inputs.
        for name in ["pdf_sources.py", "status.py"]:
            subprocess.run([sys.executable, "scripts/" + name], check=True)
        # Only missing item-level sources qualify for an issue-level PDF.
        subprocess.run([sys.executable, "scripts/volumes.py"], check=True)
        (cache / "harvest.done").touch()
        if "proofs" in jobs:
            finish("proofs")
    finally:
        for p in jobs.values():
            if p.poll() is None:
                p.terminate()
        for p in jobs.values():
            p.wait()


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    run()
