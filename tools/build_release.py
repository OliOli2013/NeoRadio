#!/usr/bin/env python3
"""Build IPK and DEB from identical source. Publish metadata only with --publish."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "pkgroot/usr/lib/enigma2/python/Plugins/Extensions/NeoRadio"
CONTROL = ROOT / "release/CONTROL"
META = dict(line.split(": ", 1) for line in (CONTROL/"control").read_text().splitlines() if ": " in line)
VERSION = META["Version"]
NAME = "%s_%s_all" % (META["Package"], VERSION)
URL = "https://raw.githubusercontent.com/OliOli2013/NeoRadio/main/releases/"
CHANGELOG = ("Nowy ekran Studio, poprawione Retro i Future, szybsza obsługa playlist, "
             "poprawki ulubionych i autostartu. 2 otwiera wyszukiwanie, 8 wyłącznik czasowy.")


def include(path):
    # The old EQ frame sequences remain available to maintainers in the source tree.
    if any(p in ("audio_ui_assets", "__pycache__", ".git", ".dist") for p in path.parts):
        return False
    if "skins" in path.parts and "audio" in path.parts:
        return False
    return path.name != "github_manifest_example.json" and path.suffix not in (
        ".pyc", ".pyo", ".tmp", ".part", ".bak", ".orig", ".swp")


def archive(base):
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.GNU_FORMAT) as tar:
            for path in sorted(base.rglob("*"), key=lambda p: p.relative_to(base).as_posix()):
                relative = path.relative_to(base)
                if not include(relative):
                    continue
                if path.is_symlink() or not (path.is_dir() or path.is_file()):
                    raise ValueError("Unexpected path %s" % path)
                entry = tar.gettarinfo(str(path), arcname=relative.as_posix())
                entry.uid = entry.gid = entry.mtime = 0
                entry.uname = entry.gname = "root"
                entry.mode = 0o755 if path.is_dir() or path.name == "postinst" else 0o644
                if path.is_dir():
                    tar.addfile(entry)
                else:
                    with path.open("rb") as source:
                        tar.addfile(entry, source)
    return out.getvalue()


def member(name, data):
    header = ("%-16s%-12s%-6s%-6s%-8s%-10s" % (name+"/", 0, 0, 0, "100644", len(data))).encode("ascii")
    return header + bytes([96, 10]) + data + (b"\n" if len(data) % 2 else b"")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Update repository packages and manifests")
    parser.add_argument("--out", type=Path, default=ROOT/"build/current")
    args = parser.parse_args()
    version = re.search(r'^PLUGIN_VERSION = "([^"]+)"', (PLUGIN/"plugin.py").read_text(), re.M)[1]
    if version != VERSION or not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
        raise SystemExit("Package version mismatch")
    dest = ROOT/"releases" if args.publish else args.out
    dest.mkdir(exist_ok=True, parents=True)
    package = (b"!<arch>\n" + member("debian-binary", b"2.0\n") +
               member("control.tar.gz", archive(CONTROL)) + member("data.tar.gz", archive(ROOT/"pkgroot")))
    digest = hashlib.sha256(package).hexdigest()
    changes = {"name": "NeoRadio", "version": VERSION, "project_page": "https://aio-iptv-projekt.pages.dev/",
               "release_page": "https://github.com/OliOli2013/NeoRadio/tree/main/releases",
               "changelog": CHANGELOG}
    checks = []
    for ext in ("ipk", "deb"):
        file = dest/(NAME+"."+ext)
        file.write_bytes(package)
        if shutil.which("dpkg-deb"):
            subprocess.run(["dpkg-deb", "--info", str(file)], check=True, stdout=subprocess.DEVNULL)
        changes[ext] = URL + file.name
        changes["sha256" if ext == "ipk" else "sha256_deb"] = digest
        checks.append("%s  %s\n" % (digest, file.name))
        print(file.name, len(package), digest)
    (dest/("SHA256_%s.txt" % VERSION)).write_text("".join(checks))
    manifest = json.dumps(changes, indent=2, ensure_ascii=False) + "\n"
    (dest/"manifest.json").write_text(manifest, encoding="utf-8")
    if args.publish:
        for path in (ROOT/"manifest.json", ROOT/"release/manifest.json", ROOT/"github_manifest_example.json",
                     PLUGIN/"github_manifest_example.json"):
            path.write_text(manifest, encoding="utf-8")
        (ROOT/"release"/(META["Package"]+"_all.ipk")).write_bytes(package)


if __name__ == "__main__":
    main()
