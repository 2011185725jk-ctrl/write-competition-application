"""Save only the reviewed paragraph of a university's public report as inert text."""
from hashlib import sha256
from urllib.parse import urlsplit

from lxml import html, etree

from material_download import fetch_bytes


def paragraphs(data):
    if len(data) > 3_000_000:
        raise ValueError("Oversized report")
    try:
        tree = html.fromstring(data.decode("utf-8-sig"), parser=html.HTMLParser(no_network=True))
    except (UnicodeError, etree.LxmlError) as exc:
        raise ValueError("Expected a UTF-8 report") from exc
    for node in tree.xpath("//style|//script|//noscript|//iframe|//input|//object"):
        node.drop_tree()
    for node in tree.xpath("//p"):
        text = " ".join(node.text_content().split())
        if 60 <= len(text) <= 8000:
            yield text


def report_file(root, row, expected, cache, offline, refresh):
    """A page can describe multiple awards. Never take a nearby project by mistake."""
    import re
    if row["kind"] != "showcase" or not row["verified"] or not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("Expected a reviewed showcase paragraph")
    page = row["page"]
    folder = root / "reports"
    if folder.is_symlink():
        raise ValueError("Non-local report directory")
    path = folder / (expected + ".txt")
    if path.is_symlink():
        raise ValueError("Non-local report file")
    if not path.exists() or (refresh and not offline):
        if offline:
            raise ValueError("No offline report")
        if page not in cache:
            data, _ = fetch_bytes(page, {urlsplit(page).hostname}, max_bytes=3_000_000)
            cache[page] = {sha256(s.encode()).hexdigest(): s for s in paragraphs(data)}
        text = cache[page].get(expected)
        if not text:
            raise ValueError("The public excerpt changed. Review the project and source again.")
        if not path.exists():
            folder.mkdir(exist_ok=True)
            with path.open("xb") as stream:
                stream.write(text.encode())
    if not path.is_file() or path.stat().st_size > 32000 or sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError("Invalid cached report")
    row.update(path=path.relative_to(root).as_posix(), report_sha256=expected)
