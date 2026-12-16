import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "collect_artifacts.py"

class CollectCustomArtifactsTests(unittest.TestCase):
    def test_ignores_symlink_to_file_outside_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            project.mkdir()
            outside = root / "secret.txt"
            outside.write_text("do not collect", encoding="utf-8")
            (project / "compilatudo.json").write_text(json.dumps({
                "version": 1, "build": {"command": "true"}, "artifacts": ["leak.txt"]
            }), encoding="utf-8")
            (project / "leak.txt").symlink_to(outside)
            output = root / "artifacts"
            result = subprocess.run([
                sys.executable, str(SCRIPT), "--project", str(project),
                "--stack", "custom", "--output", str(output)
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse((output / "leak.txt").exists())

    def test_collects_nested_glob_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = root / "project"
            (project / "dist" / "nested").mkdir(parents=True)
            (project / "dist" / "nested" / "app.bin").write_bytes(b"artifact")
            (project / "compilatudo.json").write_text(json.dumps({
                "version": 1,
                "build": {"command": "true"},
                "artifacts": ["dist/**"]
            }), encoding="utf-8")
            output = root / "artifacts"
            result = subprocess.run([
                sys.executable, str(SCRIPT), "--project", str(project),
                "--stack", "custom", "--output", str(output)
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual((output / "dist" / "nested" / "app.bin").read_bytes(), b"artifact")

if __name__ == "__main__":
    unittest.main()
