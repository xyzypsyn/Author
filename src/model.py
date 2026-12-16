from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class ImageReference:
    alt: str
    filename: str


@dataclass(frozen=True)
class MediaReference:
    filename: str
    alt: str = ""


@dataclass(frozen=True)
class Subitem:
    kind: str
    title: str
    text_html: str = ""
    media: tuple[MediaReference, ...] = ()
    filename: str = ""


@dataclass(frozen=True)
class Post:
    title: str
    date: date
    slug: str
    status: str
    summary: str
    short_form: str
    long_form: str
    images: tuple[ImageReference, ...] = ()
    subitems: tuple[Subitem, ...] = ()
