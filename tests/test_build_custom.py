import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "build_custom.py"
spec = importlib.util.spec_from_file_location("build_custom", MODULE)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

class BuildCustomTests(unittest.TestCase):
    def test_accepts_host_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "compilatudo.json").write_text(json.dumps({
                "version": 1, "build": {"command": "echo ok"}, "artifacts": ["dist/**"]
            }), encoding="utf-8")
            config = builder.load_config(root)
            self.assertEqual(config["build"]["command"], "echo ok")

    def test_accepts_docker_toolchain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "compilatudo.json").write_text(json.dumps({
                "version": 1,
                "build": {"command": "echo ok", "container": {"image": "ubuntu:24.04", "platform": "linux/amd64"}},
                "artifacts": ["dist/**"]
            }), encoding="utf-8")
            config = builder.load_config(root)
            self.assertEqual(config["build"]["container"]["image"], "ubuntu:24.04")

    def test_rejects_parent_artifact_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "compilatudo.json").write_text(json.dumps({
                "version": 1, "build": {"command": "echo ok"}, "artifacts": ["../secret"]
            }), encoding="utf-8")
            with self.assertRaises(builder.BuildConfigError):
                builder.load_config(root)

    def test_rejects_invalid_environment_variable_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "compilatudo.json").write_text(json.dumps({
                "version": 1, "env": {"BAD-NAME": "x"},
                "build": {"command": "echo ok"}, "artifacts": ["dist/**"]
            }), encoding="utf-8")
            with self.assertRaises(builder.BuildConfigError):
                builder.load_config(root)

    def test_rejects_invalid_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "compilatudo.json").write_text(json.dumps({
                "version": 1,
                "build": {"command": "echo ok", "container": {"image": "ubuntu", "shell": "fish"}},
                "artifacts": ["dist/**"]
            }), encoding="utf-8")
            with self.assertRaises(builder.BuildConfigError):
                builder.load_config(root)

if __name__ == "__main__":
    unittest.main()
