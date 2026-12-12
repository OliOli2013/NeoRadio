#!/usr/bin/env python3
"""Check binary layout, embedded source, manifest URLs, SHA-256 and updater validation."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from unittest.mock import patch
from urllib.parse import urlparse
from build_release import ROOT, VERSION, NAME, PLUGIN
from receiver_stub import plugin


def verify(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    assert manifest["version"] == plugin.PLUGIN_VERSION == VERSION
    for ext, key in (("ipk", "sha256"), ("deb", "sha256_deb")):
        path = directory / (NAME + "." + ext)
        url = urlparse(manifest[ext])
        assert url.scheme == "https" and url.path.endswith("/releases/" + path.name)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == manifest[key]
        fields = plugin.validate_update_ipk(str(path), VERSION, digest)
        assert fields["Architecture"] == "all"
        assert subprocess.check_output(["ar", "t", path]).splitlines() == [
            b"debian-binary", b"control.tar.gz", b"data.tar.gz"]
        subprocess.run(["dpkg-deb", "--info", path], stdout=subprocess.DEVNULL, check=True)
        data = subprocess.check_output(["ar", "p", path, "data.tar.gz"])
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            members = archive.getmembers()
            names = [entry.name for entry in members]
            assert len(set(names)) == len(names)
            for entry in members:
                assert not entry.name.startswith("/") and ".." not in Path(entry.name).parts
                assert entry.isfile() or entry.isdir()
                assert entry.uid == 0 and entry.gid == 0
                assert not entry.name.endswith((".pyc", ".pyo", ".tmp", ".part"))
                if entry.isfile() and entry.name.startswith("etc/"):
                    assert entry.name == "etc/enigma2/neoradio_user_stations.json.example"
                assert "audio_ui_assets" not in entry.name and "skins/audio" not in entry.name
            for source in list(PLUGIN.glob("*.py")) + list(PLUGIN.glob("skins/*.png")) + [PLUGIN/"stations.json"]:
                name = source.relative_to(ROOT/"pkgroot").as_posix()
                assert archive.extractfile(name).read() == source.read_bytes()
        with patch.object(plugin.os, "access", side_effect=lambda name, _: name.endswith("opkg" if ext == "ipk" else "dpkg")):
            info = plugin.select_package(manifest)
        assert info["suffix"] == ext
        with patch.object(plugin, "download_url_to_file",
                          side_effect=lambda url, target, timeout: Path(target).write_bytes(path.read_bytes())):
            copy = plugin.prepare_update(info)
            assert Path(copy).stat().st_size == path.stat().st_size
            plugin.remove_download(copy)
            assert not Path(copy).parent.exists()
        print("PASS", path.name, digest)
    subprocess.run(["sha256sum", "-c", "SHA256_%s.txt" % VERSION], cwd=directory, check=True)
    if directory.resolve() == (ROOT/"releases").resolve():
        assert json.loads((ROOT/"manifest.json").read_text()) == manifest
        assert (ROOT/"release"/"enigma2-plugin-extensions-neoradio_all.ipk").read_bytes() == (
            directory/(NAME+".ipk")).read_bytes()


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/"build/current")
