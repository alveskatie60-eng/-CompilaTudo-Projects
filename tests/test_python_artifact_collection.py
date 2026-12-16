import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "collect_artifacts.py"
spec = importlib.util.spec_from_file_location("collect_artifacts", MODULE)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)

class PythonArtifactCollectionTests(unittest.TestCase):
    def test_collects_source_zip_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "project"
            (root / "dist").mkdir(parents=True)
            source_zip = root / "dist" / "compilatudo-python-source.zip"
            source_zip.write_bytes(b"zip-placeholder")
            output = Path(tmp) / "artifacts"
            original = sys.argv
            try:
                sys.argv = ["collect_artifacts.py", "--project", str(root),
                            "--stack", "python", "--output", str(output)]
                self.assertEqual(collector.main(), 0)
            finally:
                sys.argv = original
            self.assertEqual((output / "dist" / source_zip.name).read_bytes(), b"zip-placeholder")

if __name__ == "__main__":
    unittest.main()
