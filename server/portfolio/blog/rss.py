import re
from email.utils import format_datetime
from xml.etree import ElementTree

from portfolio.models import Post

FEED_SIZE = 20
NOT_XML = re.compile(r"[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def build(posts: list[Post], origin: str, title: str, description: str) -> bytes:
    rss = ElementTree.Element("rss", version="2.0")
    channel = ElementTree.SubElement(rss, "channel")
    _add(channel, "title", title)
    _add(channel, "link", f"{origin}/blog")
    _add(channel, "description", description)
    for post in posts:
        link = f"{origin}/blog/{post.slug}"
        item = ElementTree.SubElement(channel, "item")
        _add(item, "title", post.title)
        _add(item, "link", link)
        _add(item, "guid", link)
        _add(item, "pubDate", format_datetime(post.publish_at, usegmt=True))
        if post.summary:
            _add(item, "description", post.summary)
        for tag in post.tags:
            _add(item, "category", tag.name)
    return ElementTree.tostring(rss, encoding="utf-8", xml_declaration=True)


def _add(parent: ElementTree.Element, name: str, text: str) -> None:
    ElementTree.SubElement(parent, name).text = NOT_XML.sub("", text)
