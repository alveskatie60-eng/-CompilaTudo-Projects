#!/usr/bin/env python3
"""Create a source archive for Python projects without package metadata."""
from __future__ import annotations
import argparse
import os
import zipfile
from pathlib import Path

EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "env", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules",
    "build", "dist", ".work", ".idea", ".vscode",
}

def package_source(project: Path) -> Path:
    project = project.resolve()
    if not project.is_dir():
        raise ValueError(f"Pasta do projeto não encontrada: {project}")
    output_dir = project / "dist"
    output_dir.mkdir(exist_ok=True)
    output = output_dir / "compilatudo-python-source.zip"
    if output.exists():
        output.unlink()
    count = 0
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for current, dirs, files in os.walk(project, followlinks=False):
            current_path = Path(current)
            dirs[:] = sorted(
                name for name in dirs
                if name not in EXCLUDED_DIRS
                and not name.startswith(".")
                and not (current_path / name).is_symlink()
            )
            for name in sorted(files):
                path = current_path / name
                if path == output or path.is_symlink() or name.endswith((".pyc", ".pyo")):
                    continue
                if current_path == project and name in {".DS_Store", "Thumbs.db"}:
                    continue
                archive.write(path, path.relative_to(project).as_posix())
                count += 1
    if count == 0:
        output.unlink(missing_ok=True)
        raise ValueError("Nenhum arquivo-fonte foi encontrado para empacotar.")
    return output

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    try:
        result = package_source(Path(args.project))
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    print(f"Pacote de código-fonte criado: {result} ({result.stat().st_size} bytes)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
