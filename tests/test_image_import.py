import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.frontmatter import SourceError
from src.image_import import normalize_image
from src.limits import MAX_DEPLOYED_FILE_BYTES


class ImageImportTests(unittest.TestCase):
    def test_asset_limit_matches_cloudflare_pages_25_mib(self) -> None:
        self.assertEqual(MAX_DEPLOYED_FILE_BYTES, 25 * 1024 * 1024)

    def test_bmp_is_converted_to_webp(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "photo.bmp"
            Image.new("RGB", (4, 3), "navy").save(source)

            converted = normalize_image(source, root / "converted")

            self.assertEqual(converted.suffix, ".webp")
            with Image.open(converted) as image:
                self.assertEqual(image.format, "WEBP")
                self.assertEqual(image.size, (4, 3))

    def test_rejects_mismatched_image_extension(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "photo.png"
            Image.new("RGB", (2, 2), "red").save(source, format="JPEG")

            with self.assertRaisesRegex(
                SourceError,
                r"file contents are JPEG, but the \.png extension requires PNG",
            ):
                normalize_image(source, root / "converted")

    def test_rejects_image_above_deployment_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "large.png"
            with source.open("wb") as handle:
                handle.truncate(MAX_DEPLOYED_FILE_BYTES + 1)

            with self.assertRaisesRegex(
                SourceError,
                f"{MAX_DEPLOYED_FILE_BYTES}-byte deployment limit",
            ):
                normalize_image(source, root / "converted")


if __name__ == "__main__":
    unittest.main()
