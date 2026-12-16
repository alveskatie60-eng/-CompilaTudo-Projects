#!/usr/bin/env python3
"""Execute a project-defined build on the runner or inside a Docker toolchain."""
from __future__ import annotations
import argparse, json, os, re, subprocess, sys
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
    if not isinstance(env, dict) or not all(isinstance(k, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) and isinstance(v, str) for k, v in env.items()):
        raise BuildConfigError("env precisa ser um objeto com chaves e valores string.")
    container = build.get("container")
    if container is not None:
        if not isinstance(container, dict) or not isinstance(container.get("image"), str) or not container["image"].strip():
            raise BuildConfigError("build.container.image precisa indicar uma imagem Docker.")
        platform = container.get("platform")
        if platform is not None and (not isinstance(platform, str) or not platform.strip()):
            raise BuildConfigError("build.container.platform precisa ser texto.")
        shell = container.get("shell", "bash")
        if shell not in ("bash", "sh"):
            raise BuildConfigError("build.container.shell aceita apenas bash ou sh.")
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
        container = config["build"].get("container")
        if container:
            shell = container.get("shell", "bash")
            shell_args = ["-euo", "pipefail", "-c", command] if shell == "bash" else ["-eu", "-c", command]
            docker = ["docker", "run", "--rm"]
            if container.get("platform"):
                docker += ["--platform", container["platform"]]
            docker += ["--volume", f"{project}:/workspace", "--workdir", "/workspace"]
            for key, value in sorted(config.get("env", {}).items()):
                docker += ["--env", f"{key}={value}"]
            docker += [container["image"], shell, *shell_args]
            invocation = docker
            print(f"Toolchain Docker: {container['image']}")
        else:
            invocation = ["bash", "-euo", "pipefail", "-c", command]
            print("Toolchain: runner Ubuntu")
        print(f"CompilaTudo custom build: {config.get('name', project.name)}")
        result = subprocess.run(invocation, cwd=project if not container else None, env=env)
        if result.returncode:
            print(f"Build custom terminou com código {result.returncode}.", file=sys.stderr)
            return result.returncode
        print("Build custom concluído.")
        return 0
    except BuildConfigError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError as exc:
        print(f"Ferramenta necessária não encontrada: {exc}", file=sys.stderr)
        return 127

if __name__ == "__main__":
    raise SystemExit(main())
