"""Incremental backup with checksums, and a check that a backup is still intact."""

import hashlib
import json
import os
import shutil

MANIFEST = "manifest.json"
FILES_DIR = "files"


def sha256_of(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()

    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            digest.update(chunk)

    return digest.hexdigest()


def _inside(child, parent):
    child, parent = os.path.realpath(child), os.path.realpath(parent)
    return os.path.commonpath([child, parent]) == parent


def load_manifest(destination):
    path = os.path.join(destination, MANIFEST)

    if not os.path.exists(path):
        return {}

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def backup(source, destination):
    """Copy new or changed files from source into destination/files. Returns a summary dict.

    Unchanged files are skipped, which is decided by comparing SHA-256 checksums with the
    manifest saved by the previous run. Files deleted from the source are kept in the backup.
    """

    if _inside(destination, source):
        raise ValueError("the backup folder must not be inside the folder being backed up")

    manifest = load_manifest(destination)
    copied, skipped = [], []

    for root, _, files in os.walk(source):
        for name in sorted(files):
            path = os.path.join(root, name)
            if os.path.islink(path):
                continue

            rel = os.path.relpath(path, source).replace(os.sep, "/")
            checksum = sha256_of(path)
            target = os.path.join(destination, FILES_DIR, *rel.split("/"))

            if manifest.get(rel) == checksum and os.path.exists(target):
                skipped.append(rel)
                continue

            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(path, target)
            manifest[rel] = checksum
            copied.append(rel)

    os.makedirs(destination, exist_ok=True)
    with open(os.path.join(destination, MANIFEST), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)

    return {"copied": copied, "skipped": skipped, "total": len(manifest)}


def verify(destination):
    """Re-hash every backed-up file and report which are ok, missing or corrupted."""

    manifest = load_manifest(destination)
    report = {"ok": [], "missing": [], "corrupted": []}

    for rel, expected in sorted(manifest.items()):
        target = os.path.join(destination, FILES_DIR, *rel.split("/"))

        if not os.path.exists(target):
            report["missing"].append(rel)
        elif sha256_of(target) != expected:
            report["corrupted"].append(rel)
        else:
            report["ok"].append(rel)

    return report
