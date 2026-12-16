import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "collect_artifacts.py"
spec = importlib.util.spec_from_file_location("collect_artifacts", MODULE)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)

class NodeArtifactCollectionTests(unittest.TestCase):
    def test_collects_html_and_nested_binary_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            (root / "dist" / "assets").mkdir(parents=True)
            (root / "dist" / "index.html").write_text("<html></html>", encoding="utf-8")
            (root / "dist" / "assets" / "logo.png").write_bytes(b"image")
            output = Path(tmp) / "artifacts"
            original = sys.argv
            try:
                sys.argv = ["collect_artifacts.py", "--project", str(root),
                            "--stack", "node", "--output", str(output)]
                self.assertEqual(collector.main(), 0)
            finally:
                sys.argv = original
            self.assertTrue((output / "dist" / "index.html").is_file())
            self.assertTrue((output / "dist" / "assets" / "logo.png").is_file())

if __name__ == "__main__":
    unittest.main()
