import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "package_python_source.py"
spec = importlib.util.spec_from_file_location("package_python_source", MODULE)
package_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package_module)

class PackagePythonSourceTests(unittest.TestCase):
    def test_creates_source_archive_and_excludes_generated_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "main.py").write_text("print('hello')\n", encoding="utf-8")
            (root / "requirements.txt").write_text("requests==2.32.0\n", encoding="utf-8")
            (root / ".venv" / "lib").mkdir(parents=True)
            (root / ".venv" / "lib" / "secret.py").write_text("ignored", encoding="utf-8")
            result = package_module.package_source(root)
            with zipfile.ZipFile(result) as archive:
                names = set(archive.namelist())
            self.assertIn("main.py", names)
            self.assertIn("requirements.txt", names)
            self.assertFalse(any(name.startswith(".venv/") for name in names))
            self.assertFalse(any(name.startswith("dist/") for name in names))

    def test_rejects_empty_source_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".venv").mkdir()
            (root / ".venv" / "only.py").write_text("ignored", encoding="utf-8")
            with self.assertRaises(ValueError):
                package_module.package_source(root)

if __name__ == "__main__":
    unittest.main()
