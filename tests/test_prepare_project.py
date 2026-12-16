import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "prepare_project.py"
spec = importlib.util.spec_from_file_location("prepare_project", MODULE)
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)

class PrepareProjectTests(unittest.TestCase):
    def test_extract_and_detect_python_project_in_nested_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            archive = tmp / "source.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("Example/pyproject.toml", "[build-system]\nrequires=[]\nbuild-backend='setuptools.build_meta'\n")
                z.writestr("Example/src/demo.py", "print('ok')\n")
            destination = tmp / "out"
            prepare.safe_extract(archive, destination)
            root = prepare.locate_project(destination)
            self.assertEqual(root.name, "Example")
            self.assertEqual(prepare.classify(root), "python")

    def test_reject_path_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            archive = tmp / "bad.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("../escape.txt", "no")
            with self.assertRaises(prepare.ProjectError):
                prepare.safe_extract(archive, tmp / "out")

    def test_reject_multiple_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name in ("one", "two"):
                folder = tmp / name
                folder.mkdir()
                (folder / "pyproject.toml").write_text("[project]\nname='x'\n")
            with self.assertRaises(prepare.ProjectError):
                prepare.locate_project(tmp)

    def test_detect_android_gradle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "settings.gradle").write_text("include ':app'\n")
            (root / "app").mkdir()
            (root / "app" / "build.gradle").write_text("plugins { id 'com.android.application' }\n")
            self.assertEqual(prepare.classify(root), "android_gradle")

if __name__ == "__main__":
    unittest.main()
