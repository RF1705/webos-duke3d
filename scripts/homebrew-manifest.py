"""Generate the webOS Homebrew Channel manifest after ares-package."""
import hashlib
import json
import sys
from pathlib import Path

stage, dist = map(Path, sys.argv[1:])
info = json.loads((stage / "appinfo.json").read_text())
manifest = {key: info[key] for key in ("id", "version", "type", "title")}
ipk, = dist.glob(f"{info['id']}_{info['version']}_*.ipk")
repo = "RF1705/webos-duke3d"
tag = f"nnbuild-v{info['version']}"
icon = info["extraLargeIcon"]
if not (stage / icon).is_file() or not ipk.stat().st_size:
    raise ValueError("Missing app icon or empty IPK")
with ipk.open("rb") as package:
    digest = hashlib.sha256()
    for chunk in iter(lambda: package.read(1024 * 1024), b""):
        digest.update(chunk)
manifest.update(
    appDescription="Duke Nukem 3D for webOS. Requires your own original DUKE3D.GRP.",
    sourceUrl=f"https://github.com/{repo}",
    iconUri=f"https://raw.githubusercontent.com/{repo}/{tag}/package/nnbuild-icons/{icon}",
    ipkUrl=f"https://github.com/{repo}/releases/download/{tag}/{ipk.name}",
    ipkHash={"sha256": digest.hexdigest()},
    ipkSize=ipk.stat().st_size,
)
(dist / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
