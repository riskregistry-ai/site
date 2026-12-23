"""Generate crawler files and reading guides for the public site."""

import xml.etree.ElementTree as ET
from pathlib import Path

from .catalog import canonical_id, record_path


def write_crawler_files(site: Path, origin: str, routes):
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for route in sorted(routes):
        if route != "/404":
            ET.SubElement(ET.SubElement(sitemap, "url"), "loc").text = origin + route
    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(
        site / "sitemap.xml", encoding="utf-8", xml_declaration=True
    )
    (site / "robots.txt").write_text(
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /auth/\n"
        "Disallow: /api/auth/\n"
        "Disallow: /account/\n"
        "Disallow: /accounts/\n"
        "Disallow: /mcp$\n\n"
        f"Sitemap: {origin}/sitemap.xml\n",
        encoding="utf-8",
    )


def write_discovery(site: Path, env):
    values = env.globals
    text = values["text"]
    rr = values["rr"]
    origin = values["origin"]
    archive = values["archive"]
    data = values["data"]
    example = values["sample"]["id"]
    citation = f"riskregistry:{example}@{rr.edition_version}"
    version = text(
        values["preview_key"] + ".version" if values["preview"] else "common.release",
        version=rr.version,
    )
    records = text("home.records")
    if rr.editions:
        records += " " + text("home.crosswalks")
    intro = (
        f"# {text('site.title')}\n\n> {text('home.intro')}\n>\n> {records}\n>\n"
        f"> {text('common.goal')}\n\n{version}"
    )
    if rr.prerelease:
        intro += "\n\n" + text("beta.cite", archive=values["archive"] + "/")

    def entry(key, path):
        return f"- [{text(key)}]({origin}{path})"

    classes = [
        f"- [{canonical_id(c['id'])} · {c['name']}]({origin}{record_path(c['id'])}.md) {c['description']}"
        for c in rr.core["classes"]
    ]
    topics = values["topic_guides"].values()
    comparisons = values["framework_comparisons"]
    articles = []
    if comparisons:
        articles = [
            f"\n## {text('compare.title')}\n",
            entry("compare.title", "/compare.md"),
            *(f"- [{c['title']}]({origin}{c['path']}.md)" for c in comparisons),
        ]
    studies = values["corpus_studies"]
    study_entries = []
    if studies:
        study_entries = [
            f"\n## {text('studies.title')}\n",
            entry("studies.title", "/studies.md"),
            *(f"- [{s['title']}]({origin}{s['path']}.md)" for s in studies),
        ]
    index = [
        intro,
        f"\n## {text('nav.classification')}\n",
        entry("site.title", "/index.md"),
        entry("browse.title", "/browse.md"),
        *classes,
        *([f"\n## {text('home.topics')}\n"] if topics else []),
        *(f"- [{t['title']}]({origin}{t['path']}.md)" for t in topics),
        f"\n## {text('use.title')}\n",
        f"- [{example}]({origin}{record_path(example)}.md) {text('discovery.read')}",
        f"- [{citation}]({origin}{archive}{record_path(example)}.md) {text('discovery.cite')}",
        entry("nav.use", "/use.md"),
        entry("walkthrough.title", "/use/walkthrough.md"),
        entry("faq.title", "/use/faq.md"),
        entry("nav.licensing", "/use/licensing.md"),
        entry("nav.releases", "/releases.md"),
        entry("about.title", "/about.md"),
        entry("governance.title", "/governance.md"),
        entry("help.title", "/help.md"),
        f"\n## {text('nav.methodology')}\n",
        entry("method.title", "/methodology.md"),
        entry("spec.title", "/spec.md"),
        entry("boundaries.title", "/boundaries.md"),
        entry("decisions.title", "/decisions.md"),
        entry("data.crosswalks", "/frameworks.md") + " " + text("discovery.crosswalks"),
        *articles,
        *study_entries,
        f"\n## {text('home.data.title')}\n",
        entry("discovery.full", "/llms-full.txt"),
        entry("discovery.registry", f"{data}/registry.md"),
        entry("data.csv_risks", f"{data}/risks.csv"),
        entry("data.csv_relationships", f"{data}/relationships.csv"),
        entry("discovery.data", "/data.md"),
        entry("discovery.manifest", f"{data}/manifest.json"),
        f"- [{text('discovery.openapi')}]({values['api']}/openapi.json) "
        + text("discovery.query", version=rr.version),
        entry("data.webmcp", "/data/#webmcp") + " " + text("data.browser_tools"),
        entry("data.mcp", "/mcp") + " " + text("data.operations"),
    ]
    (site / "llms.txt").write_text("\n".join(index) + "\n", encoding="utf-8")

    # Keep the crosswalks separate. Their individual decisions are linked from risks.
    with (site / "llms-full.txt").open("w", encoding="utf-8") as full:
        full.write(intro + "\n\n")
        for name, label in (
            ("browse", "browse.title"),
            ("frameworks", "data.crosswalks"),
            ("use/licensing", "nav.licensing"),
            ("about", "about.title"),
            ("governance", "governance.title"),
            ("help", "help.title"),
        ):
            full.write(entry(label, f"{archive}/{name}.md") + "\n")
        for name in (
            "methodology",
            "spec",
            "decisions",
            *(t["path"].lstrip("/") for t in topics),
            *(["compare"] if comparisons else []),
            *(c["path"].lstrip("/") for c in comparisons),
            *(["studies"] if studies else []),
            *(s["path"].lstrip("/") for s in studies),
        ):
            guide = site / archive.lstrip("/") / f"{name}.md"
            full.write("\n" + guide.read_text(encoding="utf-8").strip() + "\n")
        registry = site / data.lstrip("/") / "registry.md"
        full.write("\n" + registry.read_text(encoding="utf-8"))
