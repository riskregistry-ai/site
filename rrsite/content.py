"""Render public Markdown and the site's own keyed copy at build time."""

import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

import markdown
from markupsafe import Markup, escape

VARIABLE = re.compile(r"{{\s*([a-z][a-z0-9_]*)\s*}}")
RULE_REF = re.compile(
    r"\b(?P<single>Rule\s+(?P<num>10|[1-9]))(?![0-9A-Za-z-]|\.\w)"
    r"|\b(?P<plural>Rules\s+)(?P<nums>(?:10|[1-9])(?:\s*(?:,\s*(?:and\s+|or\s+)?|\s+(?:and|or|through|to)\s+|[–-])\s*(?:10|[1-9]))+)(?![0-9A-Za-z-]|\.\w)"
)
RULE_NUMBER = re.compile(r"10|[1-9]")
SKIP_RULE_TAGS = {
    "a",
    "blockquote",
    "code",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "pre",
}
HTML_SKIP_TOKEN = re.compile(
    r"(<a\b[^>]*>.*?</a>|<code\b[^>]*>.*?</code>|<pre\b[^>]*>.*?</pre>|<[^>]+>)",
    re.DOTALL | re.IGNORECASE,
)


def iter_rule_segments(text, rules, spec=""):
    """Yield (is_link, text_chunk, href) spans resolving numbered Rule citations."""
    if not rules or "Rule" not in text:
        yield False, text, None
        return
    offset = 0
    for match in RULE_REF.finditer(text):
        if match.start() > offset:
            yield False, text[offset : match.start()], None
        if match.group("single"):
            num = match.group("num")
            rule = rules.get(num)
            if rule:
                yield True, match.group("single"), f"{spec}#{rule['id']}"
            else:
                yield False, match.group(0), None
        else:
            nums_text = match.group("nums")
            if not any(m.group() in rules for m in RULE_NUMBER.finditer(nums_text)):
                yield False, match.group(0), None
            else:
                yield False, match.group("plural"), None
                sub_offset = 0
                for sub in RULE_NUMBER.finditer(nums_text):
                    if sub.start() > sub_offset:
                        yield False, nums_text[sub_offset : sub.start()], None
                    num = sub.group()
                    rule = rules.get(num)
                    if rule:
                        yield True, num, f"{spec}#{rule['id']}"
                    else:
                        yield False, num, None
                    sub_offset = sub.end()
                if sub_offset < len(nums_text):
                    yield False, nums_text[sub_offset:], None
        offset = match.end()
    if offset < len(text):
        yield False, text[offset:], None


def link_rules_html(rendered, rules, spec=""):
    """Link unlinked Rule citations inside rendered HTML fragments."""
    raw = str(rendered)
    if not rules or "Rule" not in raw:
        return rendered
    out = []
    for part in HTML_SKIP_TOKEN.split(raw):
        if not part:
            continue
        if part.startswith("<"):
            out.append(part)
            continue
        for is_link, chunk, href in iter_rule_segments(part, rules, spec):
            if is_link:
                out.append(f'<a href="{escape(href)}">{chunk}</a>')
            else:
                out.append(chunk)
    return Markup("".join(out))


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


class RuleLinkTree(markdown.treeprocessors.Treeprocessor):
    """Link plain-text Rule citations in Markdown prose to the release's spec anchors."""

    def _visit(self, element):
        if element.tag in SKIP_RULE_TAGS:
            return
        children = list(element)
        for child in children:
            self._visit(child)
        if element.text and "Rule" in element.text:
            segments = list(iter_rule_segments(element.text, self.rules, self.spec))
            if any(is_link for is_link, _, _ in segments):
                element.text = ""
                insert_at = 0
                last_link = None
                for is_link, chunk, href in segments:
                    if not is_link:
                        if last_link is None:
                            element.text += chunk
                        else:
                            last_link.tail = (last_link.tail or "") + chunk
                    else:
                        anchor = ET.Element("a", {"href": href})
                        anchor.text = chunk
                        anchor.tail = ""
                        element.insert(insert_at, anchor)
                        insert_at += 1
                        last_link = anchor
        for child in children:
            if child.tail and "Rule" in child.tail:
                segments = list(iter_rule_segments(child.tail, self.rules, self.spec))
                if any(is_link for is_link, _, _ in segments):
                    idx = list(element).index(child)
                    child.tail = ""
                    insert_at = idx + 1
                    last_node = child
                    for is_link, chunk, href in segments:
                        if not is_link:
                            last_node.tail = (last_node.tail or "") + chunk
                        else:
                            anchor = ET.Element("a", {"href": href})
                            anchor.text = chunk
                            anchor.tail = ""
                            element.insert(insert_at, anchor)
                            insert_at += 1
                            last_node = anchor

    def run(self, root):
        self._visit(root)


def render_guide(text, *, site=False, baselevel=1, rules=None, spec=""):
    parser = markdown.Markdown(
        extensions=["tables", "toc", "sane_lists"],
        extension_configs={"toc": {"baselevel": baselevel}},
    )
    parser.preprocessors.deregister("html_block")
    parser.inlinePatterns.deregister("html")
    links = SafeLinkTree(parser)
    links.site = site
    parser.treeprocessors.register(links, "public_links", 0)
    if rules:
        rule_tree = RuleLinkTree(parser)
        rule_tree.rules = rules
        rule_tree.spec = spec
        parser.treeprocessors.register(rule_tree, "rule_links", -1)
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
