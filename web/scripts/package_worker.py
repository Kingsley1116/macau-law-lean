"""Bundle only the prebuilt Worker and public static assets. Run after npm run verify."""

from hashlib import sha256
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

web = Path(__file__).resolve().parents[1]
output = web / ".cloudflare/output/v1"
worker = output / "workers/default"
assets = worker / "assets"
required = [
    output / "config.json",
    worker / "worker.config.json",
    worker / "bundle/assets/reader.js",
    assets / "index.html",
    assets / "pt/index.html",
    assets / "assets/reader.js",
    assets / "data/release.json",
    assets / "_headers",
]
if not all(p.is_file() for p in required) or len(list(assets.rglob("*.html"))) != 664:
    raise SystemExit("Incomplete Worker output. Run npm run verify first.")

try:
    revision = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=web, stderr=subprocess.DEVNULL, text=True
    ).strip()
except (OSError, subprocess.CalledProcessError):
    revision = "local"

package = "macau-law-worker-" + revision
target = web.parent / ".cache" / (package + ".zip")
target.parent.mkdir(exist_ok=True)
files = [web / "DEPLOY.md"] + sorted(p for p in output.rglob("*") if p.is_file())
manifest = []
with ZipFile(target.with_suffix(".zip.part"), "w", ZIP_DEFLATED, compresslevel=7) as archive:
    for item in files:
        if item.is_symlink() or item.name == ".DS_Store":
            continue
        name = item.relative_to(web).as_posix()
        data = item.read_bytes()
        manifest.append(f"{sha256(data).hexdigest()}  {name}\n")
        archive.writestr(f"{package}/{name}", data)
    archive.writestr(f"{package}/SHA256SUMS", "".join(manifest))

target.with_suffix(".zip.part").replace(target)
print(f"{target}  {target.stat().st_size:,} bytes")
print("SHA-256", sha256(target.read_bytes()).hexdigest())
