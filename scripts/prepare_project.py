#!/usr/bin/env python3
"""Safely unpack a project archive and identify one supported project root."""
from __future__ import annotations
import argparse, json, os, re, shutil, stat, sys, zipfile
from pathlib import Path, PurePosixPath

MAX_ARCHIVE_BYTES = 2 * 1024**3
MAX_FILES = 50000
MAX_UNCOMPRESSED_BYTES = 6 * 1024**3
SKIP_DIRS = {".git", ".godot", "node_modules", "vendor", "Library", "Temp",
             ".work", ".venv", "venv", "__pycache__", "build", "dist", "target"}
MARKERS = ("compilatudo.json", "project.godot", "pubspec.yaml", "package.json", "pyproject.toml",
           "requirements.txt", "CMakeLists.txt", "Cargo.toml", "go.mod", "pom.xml",
           "settings.gradle", "settings.gradle.kts", "gradlew", "build.gradle", "Package.swift",
           "build.gradle.kts", "global.json")

class ProjectError(Exception):
    pass

def safe_extract(archive: Path, destination: Path) -> None:
    if not archive.is_file():
        raise ProjectError(f"Arquivo ZIP não encontrado: {archive}")
    if archive.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ProjectError("O ZIP excede o limite de 2 GiB.")
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    seen = set()
    total = 0
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_FILES:
            raise ProjectError(f"O ZIP contém mais de {MAX_FILES} itens.")
        for info in infos:
            name = info.filename.replace("\\", "/")
            while name.startswith("./"):
                name = name[2:]
            path = PurePosixPath(name)
            if not name or path.is_absolute() or any(part in ("..", ".") for part in path.parts):
                raise ProjectError(f"Caminho inseguro dentro do ZIP: {info.filename}")
            if path.parts and ":" in path.parts[0]:
                raise ProjectError(f"Caminho de unidade não permitido: {info.filename}")
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                raise ProjectError(f"Links simbólicos não são permitidos: {info.filename}")
            if info.flag_bits & 0x1:
                raise ProjectError("ZIP protegido por senha não é aceito.")
            key = path.as_posix().casefold()
            if key in seen:
                raise ProjectError(f"Item duplicado no ZIP: {info.filename}")
            seen.add(key)
            total += info.file_size
            if total > MAX_UNCOMPRESSED_BYTES:
                raise ProjectError("O conteúdo descompactado excede o limite de 6 GiB.")
            if info.file_size > 100 * 1024**2 and info.compress_size and info.file_size / info.compress_size > 200:
                raise ProjectError(f"Taxa de compressão suspeita: {info.filename}")
            target = (root / Path(*path.parts)).resolve()
            try:
                target.relative_to(root)
            except ValueError:
                raise ProjectError(f"O ZIP tenta gravar fora da pasta de destino: {info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)

def has_marker(folder: Path) -> bool:
    if any((folder / marker).is_file() for marker in MARKERS):
        return True
    if (folder / "ProjectSettings" / "ProjectVersion.txt").is_file():
        return True
    if any(folder.glob("*.sln")) or any(folder.glob("*.csproj")):
        return True
    if any(folder.glob("*.xcodeproj")) or any(folder.glob("*.xcworkspace")):
        return True
    return False

def locate_project(base: Path) -> Path:
    base = base.resolve()
    if has_marker(base):
        return base
    candidates = []
    for current, dirs, _files in os.walk(base):
        current_path = Path(current)
        depth = len(current_path.relative_to(base).parts)
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        if depth >= 6:
            dirs[:] = []
        if current_path != base and has_marker(current_path):
            candidates.append(current_path)
    candidates.sort(key=lambda p: (len(p.relative_to(base).parts), str(p)))
    roots = []
    for item in candidates:
        if not any(parent == item or parent in item.parents for parent in roots):
            roots.append(item)
    if not roots:
        raise ProjectError("Nenhum projeto reconhecido. Envie um ZIP com os arquivos-fonte na raiz ou informe a pasta do projeto.")
    if len(roots) > 1:
        choices = ", ".join(str(p.relative_to(base)) for p in roots[:8])
        raise ProjectError(f"Encontrei vários projetos ({choices}). Informe project_dir no disparo do workflow.")
    return roots[0]

def classify(project: Path) -> str:
    if any(project.glob("*.xcodeproj")) or any(project.glob("*.xcworkspace")):
        return "xcode"
    if (project / "compilatudo.json").is_file():
        return "custom"
    if (project / "project.godot").is_file():
        return "godot"
    if (project / "Package.swift").is_file():
        return "swift"
    if (project / "pubspec.yaml").is_file():
        if not (project / "android").is_dir():
            raise ProjectError("Flutter detectado, mas a pasta android/ não existe. Gere a plataforma Android antes de compilar.")
        return "flutter"
    package = project / "package.json"
    if package.is_file():
        try:
            data = json.loads(package.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ProjectError(f"package.json inválido: {exc}")
        deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        if "react-native" in deps and (project / "android" / "app").is_dir():
            return "react_native"
        return "node"
    gradle_files = [p for p in (project / "settings.gradle", project / "settings.gradle.kts",
                     project / "build.gradle", project / "build.gradle.kts") if p.is_file()]
    gradle_files += list(project.glob("app/build.gradle*"))
    if (project / "gradlew").is_file() or gradle_files:
        android_plugin = False
        for file in list(project.glob("*.gradle")) + list(project.glob("*.gradle.kts")) + list(project.glob("app/*.gradle*")):
            try:
                content = file.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if any(token in content for token in ("com.android.application", "com.android.library",
                                                   "libs.plugins.android.application", "libs.plugins.android.library")):
                android_plugin = True
        if android_plugin or (project / "app" / "src" / "main").is_dir():
            return "android_gradle"
        return "gradle"
    if (project / "pom.xml").is_file():
        return "maven"
    if (project / "pyproject.toml").is_file() or (project / "requirements.txt").is_file():
        return "python"
    if (project / "go.mod").is_file():
        return "go"
    if (project / "CMakeLists.txt").is_file():
        return "cmake"
    if (project / "Cargo.toml").is_file():
        return "rust"
    if (project / "global.json").is_file() or any(project.glob("*.sln")) or any(project.glob("*.csproj")):
        return "dotnet"
    if (project / "ProjectSettings" / "ProjectVersion.txt").is_file():
        return "unity"
    raise ProjectError("A tecnologia do projeto não está na lista de compiladores configurados.")

def ensure_godot_android_texture_compression(project: Path) -> None:
    """Enable the ETC2/ASTC texture import required for Android exports."""
    settings = project / "project.godot"
    content = settings.read_text(encoding="utf-8")
    key = "textures/vram_compression/import_etc2_astc"
    lines = content.splitlines()
    in_rendering = False
    found = False
    for index, line in enumerate(lines):
        section = line.strip()
        if section.startswith("[") and section.endswith("]"):
            in_rendering = section == "[rendering]"
            continue
        if in_rendering and re.match(r"^\s*" + re.escape(key) + r"\s*=", line):
            lines[index] = key + "=true"
            found = True
            break
    if not found:
        if "[rendering]" in lines:
            lines.insert(lines.index("[rendering]") + 1, key + "=true")
        else:
            lines.extend(["", "[rendering]", key + "=true"])
    settings.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

def write_output(key: str, value: str) -> None:
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            stream.write(f"{key}={value}\n")
    print(f"{key}={value}")

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive")
    parser.add_argument("--destination", default=".work/project")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--project-dir", default="")
    args = parser.parse_args()
    try:
        repo_root = Path(args.repo_root).resolve()
        archive = Path(args.archive).resolve() if args.archive else None
        destination = Path(args.destination).resolve()
        if archive is None:
            incoming = repo_root / "incoming"
            archives = sorted(incoming.glob("*.zip")) if incoming.is_dir() else []
            if len(archives) > 1:
                raise ProjectError("Há mais de um ZIP em incoming/. Deixe apenas um ou use um Release.")
            if archives:
                archive = archives[0]
        base = repo_root
        if archive:
            if destination.exists():
                shutil.rmtree(destination)
            safe_extract(archive, destination)
            base = destination
        if args.project_dir:
            candidate = (base / args.project_dir).resolve()
            try:
                candidate.relative_to(base.resolve())
            except ValueError:
                raise ProjectError("project_dir precisa ficar dentro da pasta do projeto.")
            if not candidate.is_dir():
                raise ProjectError(f"A pasta indicada não existe: {args.project_dir}")
            project = candidate
        else:
            project = locate_project(base)
        stack = classify(project)
        if stack == "godot":
            ensure_godot_android_texture_compression(project)
        try:
            relative = project.relative_to(repo_root)
            project_path = relative.as_posix() or "."
        except ValueError:
            project_path = project.as_posix()
        write_output("project_path", project_path)
        write_output("stack", stack)
        write_output("archive_used", "true" if archive else "false")
        print(f"Projeto selecionado: {project_path} | tecnologia: {stack}")
        return 0
    except (ProjectError, zipfile.BadZipFile, OSError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
