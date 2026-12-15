"""Markdown help pages -> chunks of one section each (title > heading), long sections split on paragraphs with overlap."""
import re
from dataclasses import dataclass

FRONT = re.compile(r"^---\n.*?\n---\n", re.S)
SHORTCODE = re.compile(r"\{\{<\s*/?[^>]*>\}\}")
COMMENT = re.compile(r"<!--.*?-->", re.S)
HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*$", re.M)
LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")


@dataclass
class Chunk:
    heading: str
    body: str


def title_of(md: str, fallback: str) -> str:
    m = re.search(r"^title:\s*['\"]?(.+?)['\"]?\s*$", md, re.M) or re.search(r"^#\s+(.+)$", md, re.M)
    return m.group(1).strip() if m else fallback


def clean(md: str) -> str:
    md = FRONT.sub("", md, count=1)
    md = COMMENT.sub("", md)
    md = SHORTCODE.sub("", md)
    md = LINK.sub(r"\1", md)
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def split(md: str, title: str, max_chars: int = 1400, overlap: int = 200) -> list[Chunk]:
    text = clean(md)
    parts, last, current = [], 0, title
    for m in HEADING.finditer(text):
        if m.start() > last:
            parts.append((current, text[last:m.start()]))
        current = f"{title} > {m.group(2).strip()}" if m.group(1) != "#" else title
        last = m.end()
    parts.append((current, text[last:]))
    out: list[Chunk] = []
    for heading, body in parts:
        body = body.strip()
        if len(body) < 40:
            continue
        while len(body) > max_chars:
            cut = body.rfind("\n\n", 0, max_chars)
            cut = cut if cut > max_chars // 2 else max_chars
            out.append(Chunk(heading, body[:cut].strip()))
            body = body[max(cut - overlap, 0):].strip()
        out.append(Chunk(heading, body))
    return out
