import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "verify_artifacts.py"
spec = importlib.util.spec_from_file_location("verify_artifacts", MODULE)
verify_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify_module)

class VerifyArtifactsTests(unittest.TestCase):
    def test_valid_apk_writes_sha256_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            apk = root / "app-debug.apk"
            with zipfile.ZipFile(apk, "w") as archive:
                archive.writestr("AndroidManifest.xml", "binary-manifest-placeholder")
                archive.writestr("classes.dex", "dex-placeholder")
            manifest = verify_module.verify(root)
            self.assertEqual(manifest["artifact_count"], 1)
            self.assertEqual(len(manifest["artifacts"][0]["sha256"]), 64)
            self.assertTrue((root / "build-manifest.json").is_file())
            saved = json.loads((root / "build-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["artifact_count"], 1)
            self.assertEqual(saved["artifacts"][0]["file"], "app-debug.apk")


    def test_valid_aab_bundle_manifest_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            aab = root / "app-release.aab"
            with zipfile.ZipFile(aab, "w") as archive:
                archive.writestr("base/manifest/AndroidManifest.xml", "binary-manifest-placeholder")
                archive.writestr("base/dex/classes.dex", "dex-placeholder")
            manifest = verify_module.verify(root)
            self.assertEqual(manifest["artifact_count"], 1)
            self.assertEqual(manifest["artifacts"][0]["file"], "app-release.aab")

    def test_reject_aab_without_bundle_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(root / "broken.aab", "w") as archive:
                archive.writestr("base/resources.pb", "not a bundle manifest")
            with self.assertRaises(verify_module.ArtifactError):
                verify_module.verify(root)

    def test_reject_invalid_apk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "broken.apk").write_bytes(b"not a zip")
            with self.assertRaises(verify_module.ArtifactError):
                verify_module.verify(root)

    def test_reject_zip_without_android_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(root / "not-an-apk.apk", "w") as archive:
                archive.writestr("readme.txt", "not android")
            with self.assertRaises(verify_module.ArtifactError):
                verify_module.verify(root)

    def test_reject_empty_artifact_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(verify_module.ArtifactError):
                verify_module.verify(Path(tmp))

if __name__ == "__main__":
    unittest.main()
