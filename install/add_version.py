#!/usr/bin/env python3
"""Kurulum sayfasına bir IPA sürümü ekler.

    python -I install/add_version.py <ipa> --branch camera-plates --note "Kısa açıklama" [--label Test]

IPA install/v/<build>/Rideboard.ipa olarak kopyalanır, yanına manifest.plist
yazılır, install/versions.json listesinin başına eklenir ve install/manifest.plist
(eski bağlantılar) en yeni sürümü gösterir. Aynı build yeniden eklenirse
güncellenir. --remove <build> bir sürümü listeden ve diskten kaldırır.
"""
import argparse
import datetime
import json
import pathlib
import plistlib
import shutil
import sys
import zipfile

BASE = "https://samet-y.github.io/rideboard-site"
HERE = pathlib.Path(__file__).resolve().parent
LIST = HERE / "versions.json"


def manifest(ipa_url: str, bundle: str, version: str) -> bytes:
    return plistlib.dumps({
        "items": [{
            "assets": [
                {"kind": "software-package", "url": ipa_url},
                {"kind": "display-image", "url": f"{BASE}/icon.png"},
                {"kind": "full-size-image", "url": f"{BASE}/icon.png"},
            ],
            "metadata": {
                "bundle-identifier": bundle,
                "bundle-version": version,
                "kind": "software",
                "title": "Rideboard",
            },
        }]
    })


def ipa_info(path: pathlib.Path):
    z = zipfile.ZipFile(path)
    name = next(n for n in z.namelist()
                if n.count("/") == 2 and n.endswith(".app/Info.plist"))
    p = plistlib.loads(z.read(name))
    return p["CFBundleIdentifier"], p["CFBundleShortVersionString"], p["CFBundleVersion"]


def load():
    return json.loads(LIST.read_text(encoding="utf-8")) if LIST.exists() else []


def save(items):
    LIST.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if items:
        top = items[0]
        (HERE / "manifest.plist").write_bytes(
            manifest(f"{BASE}/install/v/{top['build']}/Rideboard.ipa", top["bundle"], top["version"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ipa", nargs="?")
    ap.add_argument("--branch", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--label", default="Test")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--remove")
    a = ap.parse_args()
    items = load()
    if a.remove:
        items = [i for i in items if i["build"] != a.remove]
        shutil.rmtree(HERE / "v" / a.remove, ignore_errors=True)
        save(items)
        return
    if not a.ipa:
        ap.error("IPA yolu gerekli")
    src = pathlib.Path(a.ipa)
    bundle, version, build = ipa_info(src)
    d = HERE / "v" / build
    d.mkdir(parents=True, exist_ok=True)
    if src.resolve() != (d / "Rideboard.ipa").resolve():
        shutil.copyfile(src, d / "Rideboard.ipa")
    (d / "manifest.plist").write_bytes(
        manifest(f"{BASE}/install/v/{build}/Rideboard.ipa", bundle, version))
    entry = {"build": build, "version": version, "bundle": bundle, "date": a.date,
             "branch": a.branch, "label": a.label, "note": a.note}
    items = [entry] + [i for i in items if i["build"] != build]
    save(items)
    print(f"{version} ({build}) eklendi: {d}")


if __name__ == "__main__":
    sys.exit(main())
