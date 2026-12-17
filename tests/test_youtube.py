import unittest

from src.frontmatter import SourceError
from src.youtube import extract_youtube_video_id


class YouTubeVideoIdTests(unittest.TestCase):
    def test_extracts_ids_from_supported_youtube_urls(self) -> None:
        for value in (
            "abcdefghijk",
            "https://youtu.be/abcdefghijk?si=share-token",
            "https://www.youtube.com/watch?v=abcdefghijk&t=10",
            "https://m.youtube.com/shorts/abcdefghijk",
            "https://www.youtube-nocookie.com/embed/abcdefghijk",
        ):
            with self.subTest(value=value):
                self.assertEqual(extract_youtube_video_id(value), "abcdefghijk")

    def test_rejects_non_youtube_hosts_and_malformed_ids(self) -> None:
        for value in (
            "https://youtube.com.example.org/watch?v=abcdefghijk",
            "https://example.org/embed/abcdefghijk",
            "https://youtube.com.evil/watch?v=abcdefghijk",
            "https://www.youtube.com/embed/not-an-id",
        ):
            with self.subTest(value=value):
                with self.assertRaises(SourceError):
                    extract_youtube_video_id(value)


if __name__ == "__main__":
    unittest.main()
