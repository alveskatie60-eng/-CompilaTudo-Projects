#!/usr/bin/env python3
"""Execute a project-defined CompilaTudo build manifest."""
from __future__ import annotations
import argparse, json, os, subprocess, sys
from pathlib import Path

class BuildConfigError(Exception):
    pass

def load_config(project: Path) -> dict:
    path = project / "compilatudo.json"
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BuildConfigError(f"Não foi possível ler compilatudo.json: {exc}") from exc
    if not isinstance(config, dict) or config.get("version") != 1:
        raise BuildConfigError("compilatudo.json precisa ser um objeto JSON com version=1.")
    build = config.get("build")
    if not isinstance(build, dict) or not isinstance(build.get("command"), str) or not build["command"].strip():
        raise BuildConfigError("Defina build.command como um comando de compilação não vazio.")
    artifacts = config.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts or not all(isinstance(x, str) and x.strip() for x in artifacts):
        raise BuildConfigError("Defina artifacts como uma lista não vazia de padrões relativos.")
    for pattern in artifacts:
        p = Path(pattern)
        if p.is_absolute() or ".." in p.parts:
            raise BuildConfigError(f"Padrão de artefato inseguro: {pattern}")
    env = config.get("env", {})
    if not isinstance(env, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
        raise BuildConfigError("env precisa ser um objeto com chaves e valores string.")
    return config

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    project = Path(args.project).resolve()
    try:
        config = load_config(project)
        env = os.environ.copy()
        env.update(config.get("env", {}))
        command = config["build"]["command"]
        print(f"CompilaTudo custom build: {config.get('name', project.name)}")
        result = subprocess.run(["bash", "-euo", "pipefail", "-c", command], cwd=project, env=env)
        if result.returncode:
            print(f"Build custom terminou com código {result.returncode}.", file=sys.stderr)
            return result.returncode
        print("Build custom concluído.")
        return 0
    except BuildConfigError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
