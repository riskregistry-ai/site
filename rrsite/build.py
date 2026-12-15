"""Build the current and pinned views of a public release without a database."""

import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

import jinja2
from markupsafe import Markup, escape
from weasyprint import HTML

from .catalog import (
    FIT,
    Catalog,
    canonical_id,
    copy_release,
    edition_path,
    history_items,
    link_path,
    node_path,
    record_path,
    summary,
)
from .content import SiteCopy, external, guide, render_guide
from .versions import FIRST, prerelease_url

PACKAGE = Path(__file__).parent
RR_ID = re.compile(r"(?<![\w.-])R-[0-9A-F]{4}(?:\.[0-9A-F]{3})?(?![\w-]|\.\d)")


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )


def labels(item, text):
    if item.get("protected_subject"):
        return [
            (text("record.regime"), item["protective_regime"]),
            (text("record.subject"), item["protected_subject"]),
        ]
    return [
        (text("record.control"), item["control"]),
        (text("record.object"), item["object_of_control"]),
    ]


def definition(item, text):
    pair = labels(item, text)
    lines = [item["description"]] + [f"**{label}**\n\n{body}" for label, body in pair]
    return "\n\n".join([*lines, f"**{text('record.concern')}**", item["concern"]])


def markdown_record(catalog, item, text):
    uid = item["id"]
    body = (
        definition(item, text) if catalog.types[uid] == "Risk" else item["description"]
    )
    lines = [
        f"# {canonical_id(uid)} · {item['name']}",
        text("common.release", version=catalog.version),
        body,
    ]
    for child in catalog.children[uid]:
        lines.append(f"- {canonical_id(child['id'])} · {child['name']}")
    for label, other, edge in catalog.edges[uid]:
        lines.append(
            f"**{text('edge.' + label)} {other['id']} · {other['name']}**\n\n{edge['note']}"
        )
    for key, node, link in catalog.mappings[uid]:
        secondary = ", " + text("download.secondary") if link["secondary"] else ""
        lines.append(
            f"- {catalog.editions[key]['name']} · {node} ({link['relation']}, {link['basis']}{secondary})"
        )
    return "\n\n".join(lines) + "\n"


def make_downloads(env, catalog, dest):
    """Generate readable exports from the same public records as the HTML views."""
    text = env.globals["text"]
    if "registry.md" not in catalog.manifest["files"]:
        with (dest / "registry.md").open("w", encoding="utf-8") as out:
            out.write(
                f"# {text('site.title')}\n\n{text('common.release', version=catalog.version)}\n\n"
            )
            for group in catalog.core["classes"]:
                for item in [group, *catalog.descendants[group["id"]]]:
                    out.write(markdown_record(catalog, item, text) + "\n")
    if "registry.pdf" not in catalog.manifest["files"]:
        source = env.get_template("print.html").render()
        HTML(string=source).write_pdf(dest / "registry.pdf")


def environment(catalog, args, history, copy):
    first = copy.text("release.first")
    if first != FIRST:
        raise ValueError(f"content.md: release.first must be {FIRST}")
    preview = bool(catalog.prerelease) or catalog.version < first
    official = [
        item
        for item in history
        if not preview
        and item["release"] >= first
        and not prerelease_url(item["release"])
    ]
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(PACKAGE / "templates"),
        autoescape=True,
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters.update(
        md=guide,
        identifier=canonical_id,
        pretty=lambda s: str(s).replace("_", " "),
    )
    env.globals.update(
        rr=catalog,
        manifest=catalog.manifest,
        version=catalog.version,
        origin=args.origin,
        api=args.api_origin,
        text=copy.text,
        inline=copy.inline,
        block=copy.block,
        preview=preview,
        preview_key="beta" if catalog.prerelease else "preview",
        history=official,
        external=external,
        archive="/releases/" + catalog.version,
        data="/data/" + catalog.version,
        rpath=record_path,
        epath=edition_path,
        npath=node_path,
        lpath=link_path,
        labels=lambda item: labels(item, copy.text),
        fit_types=FIT,
        sample=catalog.core["risks"][0],
    )
    return env


class Renderer:
    """All internal links are relative to the same view of the same release."""

    def __init__(self, site, env, rr, prefix):
        self.site = site
        self.env = env
        self.text = env.globals["text"]
        self.rr = rr
        self.prefix = prefix
        self.urls = set()

    def prose(self, text):
        pieces = []
        offset = 0
        for match in RR_ID.finditer(text):
            uid = match.group()
            if uid not in self.rr.records:
                continue
            pieces.append(escape(text[offset : match.start()]))
            pieces.append(
                Markup('<a class="mono" href="{}">{}</a>').format(
                    self.prefix + record_path(uid), uid
                )
            )
            offset = match.end()
        pieces.append(escape(text[offset:]))
        return Markup("").join(pieces)

    def page(
        self, path, title, template, section, payload, *, directory=False, **context
    ):
        route = self.prefix + path
        slug = unquote(route).strip("/")
        if path == "/":
            slug = (slug + "/" if slug else "") + "index"
        if slug.casefold() in self.urls:
            raise ValueError(f"Conflicting static pages at {route}")
        self.urls.add(slug.casefold())
        stem = self.site / slug
        page = stem / "index.html" if directory else Path(f"{stem}.html")
        page.parent.mkdir(exist_ok=True, parents=True)
        twin = Path(f"{stem}.json")
        write_json(twin, payload)
        output = self.env.get_template(template + ".html").render(
            path=path,
            route=route,
            title=title,
            section=section,
            prefix=self.prefix,
            twin="/" + twin.relative_to(self.site).as_posix(),
            prose=self.prose,
            **context,
        )
        page.write_text(output, encoding="utf-8")

    def render(self):
        rr = self.rr
        release = rr.version
        text = self.text
        preview = self.env.globals["preview"]
        if self.prefix:
            title = text(
                self.env.globals["preview_key"] + ".version"
                if preview
                else "common.release",
                version=release,
            )
            self.page("/", title, "release", "releases", rr.manifest)
        else:
            self.page("/", text("site.title"), "home", "", rr.manifest)
            listing = {
                "current": None if preview else release,
                "previous": self.env.globals["history"],
            }
            if preview:
                listing["pending"] = text("release.first")
            self.page(
                "/releases",
                text("nav.releases"),
                "release",
                "releases",
                listing,
                directory=True,
            )
            self.page(
                "/404",
                text("missing.title"),
                "missing",
                "",
                {"error": "missing_record"},
            )
        self.page(
            "/browse",
            text("browse.title"),
            "browse",
            "browse",
            {
                "release": release,
                "records": self.prefix + "/search-index.json",
            },
        )
        write_json(
            self.site / self.prefix.strip("/") / "search-index.json",
            {"release": release, "records": rr.index},
        )
        (self.site / self.prefix.strip("/") / "proposal.md").write_text(
            f"# {text('proposal.title')}\n\n{text('common.release', version=release)}\n\n"
            + "\n\n".join(
                "## " + text("proposal." + part)
                for part in ("identifier", "current", "case", "change")
            )
            + "\n",
            encoding="utf-8",
        )
        self.records()
        self.frameworks()
        self.guide_pages()

    def records(self):
        rr = self.rr
        for uid, item in rr.records.items():
            path = record_path(uid)
            payload = rr.public_record(item)
            for link in payload.get("links", []):
                link["url"] = self.prefix + link["url"]
            self.page(
                path,
                item["name"],
                "record",
                "browse",
                payload,
                uid=uid,
                item=item,
                kind=rr.types[uid],
                children=rr.children[uid],
                parents=rr.parents[uid],
                summaries=payload.get("child_links", []),
            )
            (self.site / (self.prefix + path + ".md").lstrip("/")).write_text(
                markdown_record(rr, item, self.text), encoding="utf-8"
            )

    def frameworks(self):
        rr = self.rr
        self.page(
            "/frameworks",
            self.text("nav.frameworks"),
            "frameworks",
            "frameworks",
            {
                "release": rr.version,
                "editions": [
                    {k: v for k, v in ed.items() if k not in {"methodology", "nodes"}}
                    for ed in rr.editions.values()
                ],
            },
            directory=True,
        )
        for key, edition in rr.editions.items():
            self.page(
                edition_path(key),
                edition["name"],
                "edition",
                "frameworks",
                {
                    "release": rr.version,
                    **edition,
                    "nodes": [summary(n) for n in edition["nodes"]],
                },
                directory=True,
                edition=edition,
            )
            for node in edition["nodes"]:
                node_id = node["id"]
                self.page(
                    node_path(key, node_id),
                    node["name"],
                    "node",
                    "frameworks",
                    {
                        "release": rr.version,
                        "edition": key,
                        **node,
                    },
                    directory=True,
                    edition=edition,
                    node=node,
                )
                for link in node["mappings"]:
                    rid = link["risk_id"]
                    self.page(
                        link_path(key, node_id, rid),
                        self.text("link.title", risk=rid, node=node_id),
                        "link",
                        "frameworks",
                        {
                            "release": rr.version,
                            "edition": key,
                            "node": node_id,
                            **link,
                        },
                        edition=edition,
                        node=node,
                        link=link,
                        item=rr.records[rid],
                    )

    def guide_pages(self):
        rr = self.rr
        for path, title, key in (
            ("methodology", self.text("method.title"), "methodology"),
            ("spec", self.text("spec.title"), "rules"),
            ("decisions", self.text("decisions.title"), "decisions"),
            ("boundaries", self.text("boundaries.title"), "boundaries"),
        ):
            content = rr.guides[key]
            # The page already has a title. Keep the source heading in the JSON twin.
            body, contents = render_guide(re.sub(r"^# [^\n]+\n", "", content, count=1))
            self.page(
                "/" + path,
                title,
                "method",
                "methodology",
                {
                    "release": rr.version,
                    "title": title,
                    "text": content,
                },
                guide_name=key,
                content=body,
                contents=contents,
            )
        for path, title in (
            ("/use", self.text("use.title")),
            ("/use/faq", self.text("faq.title")),
            ("/use/licensing", self.text("nav.licensing")),
        ):
            payload = {
                "release": rr.version,
                "title": title,
                "citation": f"riskregistry:{self.env.globals['sample']['id']}@{rr.version}",
            }
            if rr.prerelease:
                payload["prerelease"] = rr.prerelease
            if path == "/use/licensing" and self.env.globals["permissions"]:
                data = self.env.globals["data"]
                payload.update(
                    license=f"{data}/LICENSE.txt",
                    additional_permissions=f"{data}/ADDITIONAL-PERMISSIONS.md",
                )
            self.page(path, title, "use", "use", payload, directory=path == "/use")
        self.page(
            "/data",
            self.text("nav.data"),
            "data",
            "data",
            {
                "release": rr.version,
                "manifest": f"/data/{rr.version}/manifest.json",
                "openapi": self.env.globals["api"] + "/openapi.json",
                "mcp": self.env.globals["origin"] + "/mcp",
            },
            directory=True,
        )


def build(args):
    dest = args.output
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ValueError(f"Choose a new or empty output directory: {dest}")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent, prefix=".rr-stage-") as temp:
        site = Path(temp) / "www"
        release, manifest = copy_release(args.release, site, args.manifest_sha256)
        catalog = Catalog(release, manifest)
        version = catalog.version
        copy = SiteCopy((PACKAGE.parent / "content.md").read_text(encoding="utf-8"))
        text = copy.text
        env = environment(catalog, args, history_items(args.history, version), copy)
        # Earlier distributions predate the grant. Read only the verified, staged files.
        licensing = {"LICENSE.txt", "ADDITIONAL-PERMISSIONS.md"}
        env.globals["permissions"] = None
        if licensing.intersection(manifest["files"]):
            if not licensing.issubset(manifest["files"]):
                raise ValueError("Incomplete licensing files in the distribution")
            source = (release / "ADDITIONAL-PERMISSIONS.md").read_text(encoding="utf-8")
            env.globals["permissions"] = render_guide(source, baselevel=2)[0]
        archive = site / "releases" / version
        shutil.copytree(PACKAGE / "assets", archive / "assets")
        script = archive / "assets/registry.js"
        script.write_text(
            copy.javascript(script.read_text(encoding="utf-8")), encoding="utf-8"
        )
        make_downloads(env, catalog, release)
        for prefix in ("", "/releases/" + version):
            Renderer(site, env, catalog, prefix).render()
        (site / "llms.txt").write_text(
            f"# {text('site.title')}\n\n{text('common.release', version=version)}\n\n"
            f"- [{text('discovery.data')}]({args.origin}/data/)\n"
            f"- [{text('discovery.manifest')}]({args.origin}/data/{version}/manifest.json)\n"
            f"- [{text('discovery.openapi')}]({args.api_origin}/openapi.json)\n"
            f"- [{text('data.mcp')}]({args.origin}/mcp)\n",
            encoding="utf-8",
        )
        site.replace(dest)
    return version
