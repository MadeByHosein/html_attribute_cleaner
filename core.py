import re
from html.parser import HTMLParser

import markdown

# Detect actual HTML tags (so we can clean attributes without mangling plain text).
HTML_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9:_-]*(?:\s[^<>]*|/?)>")

# Detect common Markdown markers.
MD_MARKER_RE = re.compile(
    r"(?m)(^\s{0,3}#{1,6}\s|^\s*[-*+]\s+|^\s*\d+\.\s+|^\s*>\s+|^\s*```|^\s*~~~|^\s*\|.+\|\s*$|"
    r"\*\*[^*\n]+\*\*|__[^_\n]+__|~~[^~\n]+~~|!\[[^\]]*\]\([^)]+\)|\[[^\]]+\]\([^)]+\))"
)


class AttributeStripper(HTMLParser):
    """Remove attributes from HTML tags while preserving structure/content."""

    def __init__(self, remove_links: bool = False, remove_attributes: bool = True):
        super().__init__(convert_charrefs=False)
        self.parts: list[str] = []
        self.remove_links = remove_links
        self.remove_attributes = remove_attributes
        self._a_depth = 0

    def _is_link(self, tag: str) -> bool:
        return tag.lower() == "a"

    def _start_tag_text(self, tag: str, attrs, self_closing: bool = False) -> str:
        raw = self.get_starttag_text() or ""
        match = re.match(r"<\s*([^\s/>]+)", raw)
        name = match.group(1) if match else tag
        if self.remove_attributes or not attrs:
            return f"<{name}{' /' if self_closing else ''}>"

        # Preserve attributes only when explicitly requested.
        attr_parts: list[str] = []
        for key, value in attrs:
            if value is None:
                attr_parts.append(key)
            else:
                escaped = value.replace('"', "&quot;")
                attr_parts.append(f'{key}="{escaped}"')
        attr_text = (" " + " ".join(attr_parts)) if attr_parts else ""
        return f"<{name}{attr_text}{' /' if self_closing else ''}>"

    def handle_starttag(self, tag, attrs):
        if self.remove_links and self._is_link(tag):
            self._a_depth += 1
            return
        raw = self.get_starttag_text() or ""
        self_closing = raw.rstrip().endswith("/>")
        self.parts.append(self._start_tag_text(tag, attrs, self_closing=self_closing))

    def handle_startendtag(self, tag, attrs):
        if self.remove_links and self._is_link(tag):
            return
        self.parts.append(self._start_tag_text(tag, attrs, self_closing=True))

    def handle_endtag(self, tag):
        if self.remove_links and self._is_link(tag) and self._a_depth > 0:
            self._a_depth -= 1
            return
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")

    def handle_comment(self, data):
        self.parts.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.parts.append(f"<!{decl}>")

    def handle_pi(self, data):
        self.parts.append(f"<?{data}>")

    def unknown_decl(self, data):
        self.parts.append(f"<![{data}]>")

    def result(self) -> str:
        return "".join(self.parts)


def strip_html_attributes(source: str, *, remove_links: bool = False, remove_attributes: bool = True) -> str:
    """Remove attributes from HTML tags, keeping tags and content intact."""
    parser = AttributeStripper(remove_links=remove_links, remove_attributes=remove_attributes)
    parser.feed(source)
    parser.close()
    return parser.result()


def markdown_to_html(source: str, *, preserve_structure: bool = True) -> str:
    """Convert Markdown to HTML while preserving heading/table/list/bold structures."""
    extensions = ["tables", "fenced_code", "sane_lists"]
    if preserve_structure:
        # nl2br helps keep plain line breaks in simple markdown text blocks.
        extensions.append("nl2br")
    return markdown.markdown(source, extensions=extensions)


def clean_text(
    source: str,
    *,
    remove_attributes: bool = True,
    convert_markdown: bool = True,
    remove_links: bool = False,
    preserve_structure: bool = True,
) -> str:
    """Clean HTML/Markdown text based on selected options."""
    if not source:
        return ""

    has_html = bool(HTML_TAG_RE.search(source))
    has_md = bool(MD_MARKER_RE.search(source))

    # Markdown (or mixed Markdown+HTML): convert Markdown to HTML first when enabled.
    if has_md and convert_markdown:
        html = markdown_to_html(source, preserve_structure=preserve_structure)
        return strip_html_attributes(
            html,
            remove_links=remove_links,
            remove_attributes=remove_attributes,
        )

    # HTML: process directly.
    if has_html:
        return strip_html_attributes(
            source,
            remove_links=remove_links,
            remove_attributes=remove_attributes,
        )

    # Plain text: no structural markers to clean.
    return source


def detect_content(source: str) -> dict:
    """Return lightweight content stats for UI status."""
    text = source or ""
    return {
        "has_html": bool(HTML_TAG_RE.search(text)),
        "has_markdown": bool(MD_MARKER_RE.search(text)),
        "chars": len(text),
        "lines": 0 if not text else text.count("\n") + 1,
    }


# Backward-compatible helper used by older code paths.
def clean_html(source: str, remove_links: bool = False) -> str:
    return clean_text(
        source,
        remove_attributes=True,
        convert_markdown=True,
        remove_links=remove_links,
        preserve_structure=True,
    )
