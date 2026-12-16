#!/usr/bin/env python3
"""Verify build outputs and write a SHA-256 manifest for downloaded artifacts."""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

class ArtifactError(Exception):
    pass

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def verify(directory: Path) -> dict:
    if not directory.is_dir():
        raise ArtifactError(f"Pasta de artefatos não encontrada: {directory}")
    files = sorted(p for p in directory.rglob("*") if p.is_file() and p.name != "build-manifest.json")
    if not files:
        raise ArtifactError("Nenhum artefato foi encontrado para validar.")
    records = []
    for path in files:
        suffix = path.suffix.lower()
        if suffix in {".apk", ".aab"}:
            try:
                with zipfile.ZipFile(path) as archive:
                    bad_member = archive.testzip()
                    if bad_member:
                        raise ArtifactError(f"Arquivo ZIP interno corrompido em {path.name}: {bad_member}")
                    names = set(archive.namelist())
                    if suffix == ".apk" and "AndroidManifest.xml" not in names:
                        raise ArtifactError(f"{path.name} não contém AndroidManifest.xml; não parece ser um APK Android válido.")
                    if suffix == ".aab" and not any(n.endswith("/manifest/AndroidManifest.xml") for n in names):
                        raise ArtifactError(f"{path.name} não contém manifesto Android de bundle.")
            except zipfile.BadZipFile as exc:
                raise ArtifactError(f"{path.name} não é um arquivo APK/AAB ZIP válido: {exc}") from exc
        records.append({
            "file": path.relative_to(directory).as_posix(),
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
            "type": suffix.lstrip(".") or "file",
        })
    manifest = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "artifact_count": len(records),
        "artifacts": records,
    }
    (directory / "build-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )
    return manifest

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", default="artifacts")
    args = parser.parse_args()
    try:
        manifest = verify(Path(args.directory).resolve())
    except (ArtifactError, OSError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    print(f"Artefatos verificados: {manifest['artifact_count']}")
    for item in manifest["artifacts"]:
        print(f"{item['sha256']}  {item['file']} ({item['size_bytes']} bytes)")
    print(f"Manifesto: {Path(args.directory) / 'build-manifest.json'}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
