import re
from urllib.parse import parse_qs, urlsplit

from .frontmatter import SourceError


VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")
YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "www.youtu.be",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}


def extract_youtube_video_id(value: object, context: str = "YouTube video") -> str:
    if not isinstance(value, str) or not value.strip():
        raise SourceError(f"{context}: provide a YouTube video URL or ID")

    candidate = value.strip()
    if VIDEO_ID_PATTERN.fullmatch(candidate):
        return candidate

    try:
        parsed = urlsplit(candidate)
        port = parsed.port
    except ValueError as exc:
        raise SourceError(f"{context}: invalid YouTube URL") from exc

    if (
        parsed.scheme != "https"
        or parsed.hostname is None
        or parsed.hostname.lower() not in YOUTUBE_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or port not in {None, 443}
    ):
        raise SourceError(f"{context}: use a YouTube HTTPS URL or 11-character video ID")

    host = parsed.hostname.lower()
    path_parts = [part for part in parsed.path.split("/") if part]
    video_id = ""
    if host in {"youtu.be", "www.youtu.be"} and len(path_parts) == 1:
        video_id = path_parts[0]
    elif path_parts == ["watch"]:
        video_id = parse_qs(parsed.query).get("v", [""])[0]
    elif len(path_parts) == 2 and path_parts[0] in {"embed", "shorts", "live", "v"}:
        video_id = path_parts[1]

    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise SourceError(f"{context}: URL does not contain a valid YouTube video ID")
    return video_id
