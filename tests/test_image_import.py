import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.frontmatter import SourceError
from src.image_import import normalize_image


class ImageImportTests(unittest.TestCase):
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

            with self.assertRaisesRegex(SourceError, "do not match its extension"):
                normalize_image(source, root / "converted")

    def test_rejects_image_above_deployment_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "large.png"
            with source.open("wb") as handle:
                handle.truncate(24_000_001)

            with self.assertRaisesRegex(SourceError, "24000000-byte deployment limit"):
                normalize_image(source, root / "converted")


if __name__ == "__main__":
    unittest.main()
