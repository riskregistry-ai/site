"""Render the public page body as Markdown, without duplicating the site copy."""

import re
from textwrap import indent
from urllib.parse import unquote

import tinyhtml5


def md_path(route):
    """Use the same stems as the JSON twins, including the two index pages."""
    if route.endswith("/"):
        return route + "index.md"
    return route + ".md"


def write_documents(site, pages, origin, release):
    # Resolve by actual page routes. Downloads, API calls and older releases
    # without Markdown stay at their original URLs.
    targets = {route.rstrip("/"): md_path(route) for route in pages}
    for route, page in pages.items():
        view = PageMarkdown(origin, targets, route)
        output = site / unquote(md_path(route)).lstrip("/")
        output.write_text(
            view.render(page.read_text(encoding="utf-8"), release), encoding="utf-8"
        )


def literal(value):
    """Keep text from the data and labels out of Markdown link and HTML syntax."""
    value = re.sub(r"&(?=#?\w+;)", "&amp;", value)
    value = value.replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\`*\[\]])", r"\\\1", value)


def link(label, url):
    url = url.replace("(", "%28").replace(")", "%29").replace(" ", "%20")
    return f"[{label}]({url})"


def verbatim(value):
    # A publisher can use blank lines, Markdown, HTML or fences in its own text.
    width = max((len(s) for s in re.findall(r"`+", value)), default=0)
    fence = "`" * max(3, width + 1)
    return f"\n\n{fence}\n{value}\n{fence}\n\n"


class PageMarkdown:
    """Translate the site's small set of reading elements, including disclosure contents."""

    def __init__(self, origin, targets, route):
        self.origin = origin
        self.targets = targets
        self.route = route

    def target(self, href):
        if href.startswith("#"):
            return self.origin + self.route + href
        if not href.startswith("/"):
            return href
        # Keep fragment links on HTML, whose IDs are stable across readers.
        return self.origin + self.targets.get(href.rstrip("/"), href)

    def render(self, html, release):
        # The masthead, search tools and footer aren't part of the document.
        page = tinyhtml5.parse(html, namespace_html_elements=False)
        main = page.find(".//main")
        heading = main.find(".//h1")
        title = self.contents(heading)
        identifier = main.find('.//span[@class="mono record-id"]')
        if identifier is not None:
            title = self.contents(identifier) + " · " + title
            identifier.clear()
        body = self.contents(main).strip()
        return f"# {title}\n\n{release}\n\n{body}\n"

    def contents(self, element):
        def text(value):
            return literal(" ".join(value.split())) if value else ""

        parts = []

        def add(value, spaced=True):
            if not value:
                return
            if parts:
                if value.startswith("\n") or parts[-1].endswith("\n"):
                    parts[-1] = parts[-1].rstrip("\n")
                    parts.append("\n\n")
                elif spaced and not parts[-1].endswith(("(", "“")):
                    parts.append(" ")
            parts.append(value.lstrip("\n"))

        add(text(element.text))
        for child in element:
            if child.tag == "br" and parts:
                parts[-1] += "\n\n"
            else:
                add(self.element(child))
            if child.tail:
                add(
                    text(child.tail),
                    child.tail[0].isspace()
                    or child.get("class") == "mono"
                    and child.tail[0].isalnum(),
                )
        return "".join(parts).strip()

    def element(self, el):
        tag = el.tag
        attrs = el.attrib
        classes = attrs.get("class", "").split()
        if (
            tag in {"button", "form", "noscript", "h1", "svg"}
            or "hidden" in attrs
            or attrs.get("aria-hidden") == "true"
        ):
            return ""
        if tag == "td" and el.find("a[@data-relation]") is not None:
            return self.element(el.find("a"))
        if tag == "table":
            rows = []
            for row in el.iter("tr"):
                cells = [
                    self.element(c).strip().replace("|", "\\|").replace("\n", " ")
                    for c in row
                ]
                rows.append("| " + " | ".join(cells) + " |")
                if len(rows) == 1:
                    rows.append("| " + " | ".join(["---"] * len(cells)) + " |")
            return "\n\n" + "\n".join(rows) + "\n\n"
        if tag == "pre":
            return verbatim("".join(el.itertext()))
        if tag == "figure" and "publisher-quote" in classes:
            label = self.contents(el.find("figcaption"))
            return f"\n\n**{label}**" + verbatim(el.findtext("blockquote"))
        if tag in {"ol", "ul"}:
            rows = []
            for i, item in enumerate(el, 1):
                content = self.contents(item)
                if not content:
                    continue
                if "contents" in classes:
                    rows.append(content)
                else:
                    bullet = f"{i}. " if tag == "ol" else "- "
                    rows.append(bullet + indent(content, " " * len(bullet)).lstrip())
            return (
                "\n\n" + ("\n\n" if "contents" in classes else "\n").join(rows) + "\n\n"
            )
        if tag == "summary" and el.find('span[@class="number"]') is not None:
            # The following branch already contains the linked title and children.
            return ""
        if tag == "details" and "tree" in classes:
            depth = {"class": 2, "domain": 3, "pattern": 4}
            level = next(depth[k] for k in classes if k in depth)
            return "\n\n" + "#" * level + " " + self.contents(el) + "\n\n"
        if tag == "nav" or "actions" in classes:
            items = [self.element(child).strip() for child in el]
            labels = " · ".join(item for item in items if item)
            return f"\n\n{labels}\n\n" if labels else ""
        value = self.contents(el)
        if not value:
            return ""
        if tag == "a":
            return link(attrs.get("data-relation", value), self.target(attrs["href"]))
        if tag == "code":
            return "`" + "".join(el.itertext()) + "`"
        if tag in ("strong", "b", "dt", "summary") or "field-label" in classes:
            return f"**{value}**" if tag in ("strong", "b") else f"\n\n**{value}**\n\n"
        if tag in ("em", "i"):
            return f"*{value}*"
        if tag in ("h2", "h3", "h4", "h5", "h6"):
            return "\n\n" + "#" * int(tag[1]) + " " + value + "\n\n"
        if tag == "blockquote":
            value = "> " + value.replace("\n", "\n> ")
        if tag in {
            "div",
            "article",
            "section",
            "details",
            "p",
            "aside",
            "blockquote",
            "dd",
            "dl",
        }:
            return f"\n\n{value}\n\n"
        return value
