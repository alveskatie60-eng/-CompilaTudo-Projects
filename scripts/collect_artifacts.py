#!/usr/bin/env python3
"""Collect build outputs into one uploadable folder."""
import argparse, json, shutil, sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    parser.add_argument("--stack", required=True)
    parser.add_argument("--output", default="artifacts")
    args = parser.parse_args()
    root, out = Path(args.project).resolve(), Path(args.output).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    patterns = {\n        "custom": (),
        "godot": ("*.apk", "*.aab", "*.pck"),
        "flutter": ("*.apk", "*.aab"),
        "android_gradle": ("*.apk", "*.aab", "*.aar"),
        "react_native": ("*.apk", "*.aab"),
        "gradle": ("*.jar", "*.war", "*.zip"),
        "maven": ("*.jar", "*.war", "*.zip"),
        "python": ("*.whl", "*.tar.gz", "*.zip"),
        "rust": ("*",),
        "go": ("*",),
        "cmake": ("*",),
        "dotnet": ("*",),
        "node": ("*",),
    }
    roots = {\n        "custom": (root,),
        "godot": (root / "build",),
        "flutter": (root / "build" / "app" / "outputs",),
        "android_gradle": tuple(root.glob("**/build/outputs")),
        "react_native": tuple(root.glob("**/build/outputs")),
        "gradle": (root / "build", root / "app" / "build" / "libs", *root.glob("**/build/libs")),
        "maven": (root / "target",),
        "python": (root / "dist",),
        "rust": (root / "target" / "release",),
        "go": (root / "build",),
        "cmake": (root / "build",),
        "dotnet": (root / "bin" / "Release",),
        "node": (root / "dist", root / "build"),
    }
    found = set()
    for folder in roots[args.stack]:
        if not folder.exists():
            continue
        for pattern in patterns[args.stack]:
            for item in folder.rglob(pattern):
                if not item.is_file():
                    continue
                if any(part in {".git", "node_modules", ".godot", "incremental"} for part in item.parts):
                    continue
                if args.stack == "rust" and item.suffix in {".d", ".rlib", ".rmeta"}:
                    continue
                found.add(item)
    for item in sorted(found):
        rel = item.relative_to(root) if root in item.parents else Path(item.name)
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
    if not any(p.is_file() for p in out.rglob("*")):
        print(f"Nenhum artefato reconhecido foi produzido para {args.stack}.", file=sys.stderr)
        return 2
    print(f"Artefatos coletados: {sum(1 for p in out.rglob('*') if p.is_file())}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
