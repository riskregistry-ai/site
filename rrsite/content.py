"""Render public Markdown and the site's own keyed copy at build time."""

import json
import re
from urllib.parse import urlsplit

import markdown
from markupsafe import Markup, escape

VARIABLE = re.compile(r"{{\s*([a-z][a-z0-9_]*)\s*}}")


def external(value):
    return (
        isinstance(value, str)
        and urlsplit(value).scheme in ("https", "http")
        and bool(urlsplit(value).netloc)
    )


class SafeLinkTree(markdown.treeprocessors.Treeprocessor):
    """Keep guidance links within the HTTP(S) and in-page fragment vocabulary."""

    def run(self, root):
        for element in root.iter():
            if element.tag == "a":
                href = element.get("href", "")
                if self.site:
                    if not VARIABLE.fullmatch(href):
                        raise ValueError(f"Expected a link placeholder, got {href!r}")
                elif not (href.startswith("#") or external(href)):
                    element.tag = "span"
                    element.attrib.clear()
            if element.tag == "img":
                element.tag = "span"
                element.text = element.get("alt", "")
                element.attrib.clear()
            if element.tag == "h1":
                element.tag = "h2"


def render_guide(text, *, site=False, baselevel=1):
    parser = markdown.Markdown(
        extensions=["tables", "toc", "sane_lists"],
        extension_configs={"toc": {"baselevel": baselevel}},
    )
    parser.preprocessors.deregister("html_block")
    parser.inlinePatterns.deregister("html")
    links = SafeLinkTree(parser)
    links.site = site
    parser.treeprocessors.register(links, "public_links", 0)
    body = Markup(parser.convert(text))
    return body, parser.toc_tokens


def guide(text):
    return render_guide(text)[0]


class SiteCopy:
    """Each H2 names an entry. H1s group entries for the editor."""

    def __init__(self, source):
        self.entries = {}
        self.html = {}
        headings = list(re.finditer(r"^(#{1,2})[ \t]+(.+)$", source, re.MULTILINE))
        for i, heading in enumerate(headings):
            level, key = heading.groups()
            if level == "#":
                continue
            key = key.strip()
            end = headings[i + 1].start() if i + 1 < len(headings) else len(source)
            body = source[heading.end() : end].strip()
            if not re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*", key):
                raise ValueError(f"content.md: invalid identifier {key!r}")
            if not body or key in self.entries:
                raise ValueError(f"content.md: empty or duplicate entry {key}")
            remainder = VARIABLE.sub("", body)
            if "{{" in remainder or "}}" in remainder:
                raise ValueError(f"content.md: invalid placeholder in {key}")
            self.entries[key] = body

    def _get(self, key):
        if key not in self.entries:
            raise ValueError(f"content.md: missing entry {key}")
        return self.entries[key]

    def text(self, key, **values):
        """Plain text for autoescaped labels and generated text files."""
        return self._fill(key, self._get(key), values, html=False)

    def block(self, key, **values):
        """Parse each fragment once. Insert data only after Markdown conversion."""
        if key not in self.html:
            source = self._get(key)
            try:
                self.html[key] = str(render_guide(source, site=True)[0])
            except ValueError as error:
                raise ValueError(f"content.md: {key}: {error}") from error
        return Markup(self._fill(key, self.html[key], values, html=True))

    def inline(self, key, **values):
        rendered = self.block(key, **values)
        if (
            not rendered.startswith("<p>")
            or not rendered.endswith("</p>")
            or rendered.count("<p>") != 1
        ):
            raise ValueError(f"content.md: {key} needs a single paragraph")
        return rendered[3:-4]

    def javascript(self, script):
        """Ship the interactive labels once in the release's static script."""
        marker = "/* site messages */ {}"
        if script.count(marker) != 1:
            raise ValueError("registry.js: expected one site messages marker")
        messages = {
            key.removeprefix("js."): value
            for key, value in self.entries.items()
            if key.startswith("js.")
        }
        return script.replace(marker, json.dumps(messages))

    @staticmethod
    def _fill(key, source, values, *, html):
        def replace(match):
            name = match[1]
            if name not in values:
                raise ValueError(f"content.md: missing value {name} in {key}")
            value = values[name]
            if not html:
                return str(value)
            if source.endswith('href="', 0, match.start()):
                url = str(value)
                if not (url.startswith(("/", "#")) or external(url)):
                    raise ValueError(f"content.md: invalid link {name} in {key}")
                return escape(url)
            return escape(value)

        return VARIABLE.sub(replace, source) if "{{" in source else source
