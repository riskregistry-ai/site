"""Build the current and pinned views of a public release without a database."""

import hashlib
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlencode

import jinja2
from markupsafe import Markup, escape
from weasyprint import HTML

from .annotations import annotate
from .catalog import (
    FIT,
    Catalog,
    canonical_id,
    copy_release,
    edition_path,
    history_items,
    link_path,
    node_label,
    node_path,
    record_path,
    summary,
)
from .comparisons import load_comparisons
from .content import (
    SiteCopy,
    external,
    iter_rule_segments,
    link_rules_html,
    render_guide,
)
from .discovery import write_crawler_files, write_discovery
from .documents import link as md_link
from .documents import literal, md_path, write_documents
from .exports import write_csv_exports
from .frameworks import (
    coverage_parts,
    coverage_types,
    edition_summary,
    gap_summaries,
    link_summary,
    node_summary,
    ordered,
    part_numbers,
)
from .metadata import page_metadata
from .search import build_index
from .studies import RR_ID, load_studies
from .topics import load_topics
from .versions import FIRST, prerelease_url

PACKAGE = Path(__file__).parent
SEARCH_DIR = PACKAGE.parent / "search"


def preview_asset_version(archive):
    """Standalone previews have no site tag. Key them by the files browsers load."""
    digest = hashlib.sha256()
    for path in sorted((archive / "assets").rglob("*")):
        if path.is_file():
            digest.update(path.read_bytes())
    digest.update((archive / "search-index.json").read_bytes())
    return digest.hexdigest()[:16]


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


def relation_label(link, text):
    key = link["relation"].removesuffix("_of")
    secondary = ", " + text("download.secondary") if link["secondary"] else ""
    return f"{text('method.' + key + '_title')}, {link['basis']}{secondary}"


def markdown_record(catalog, item, values, base):
    """Compact entries for the single-file download, linked to this release."""
    uid = item["id"]
    text = values["text"]
    body = (
        definition(item, text) if catalog.types[uid] == "Risk" else item["description"]
    )
    lines = [
        f"# {canonical_id(uid)} · {literal(item['name'])}",
        text("common.release", version=catalog.version),
        md_link(
            f"riskregistry:{canonical_id(uid)}@{catalog.edition_version}",
            base + record_path(uid) + ".md",
        ),
    ]
    if aliases := values["aliases"].get(uid):
        lines.append(text("record.aliases", names=literal(", ".join(aliases))))
    lines.append(body)
    for child in catalog.children[uid]:
        label = f"{canonical_id(child['id'])} · {literal(child['name'])}"
        lines.append("- " + md_link(label, base + record_path(child["id"]) + ".md"))
    if questions := values["questions"].get(uid):
        lines.append("## " + text("record.questions"))
        for _, question, answer in questions:
            lines.append("### " + literal(question))
            lines.append(
                RR_ID.sub(
                    lambda m: md_link(m[0], base + record_path(m[0]) + ".md"),
                    literal(answer),
                )
            )
    for label, other, edge in catalog.edges[uid]:
        name = md_link(other["id"], base + record_path(other["id"]) + ".md")
        lines.append(
            f"**{text('edge.' + label)} {name} · {literal(other['name'])}**\n\n{edge['note']}"
        )
    for key, node, link in catalog.mappings[uid]:
        relation = relation_label(link, text)
        source = md_link(literal(node), base + node_path(key, node) + ".md")
        decision = md_link(relation, base + link_path(key, node, uid) + ".md")
        lines.append(
            f"- {literal(catalog.editions[key]['name'])} · {source} ({decision})"
        )
    return "\n\n".join(lines) + "\n"


def make_downloads(env, catalog, dest):
    """Generate readable exports from the same public records as the HTML views."""

    def hierarchy(items):
        for item in items:
            yield item
            yield from hierarchy(catalog.children[item["id"]])

    text = env.globals["text"]
    studies = env.globals["corpus_studies"]
    write_csv_exports(catalog, dest, env.globals["origin"], studies)
    base = env.globals["origin"] + env.globals["archive"]
    if "registry.md" not in catalog.manifest["files"]:
        with (dest / "registry.md").open("w", encoding="utf-8") as out:
            out.write(
                f"# {text('site.title')}\n\n{text('common.release', version=catalog.version)}\n\n"
            )
            for item in hierarchy(catalog.core["classes"]):
                out.write(markdown_record(catalog, item, env.globals, base) + "\n")
    if "registry.pdf" not in catalog.manifest["files"]:
        source = env.get_template("print.html").render()
        HTML(string=source).write_pdf(dest / "registry.pdf")
    for study in studies:
        pdf_rel = study["downloads"]["pdf"]
        if pdf_rel not in catalog.manifest["files"]:
            pdf_target = dest / pdf_rel
            pdf_target.parent.mkdir(parents=True, exist_ok=True)
            source = env.get_template("study_print.html").render(study=study)
            HTML(string=source).write_pdf(pdf_target)


def issue_url(version, template, record=None):
    """Prefill the public registry's issue forms using their field IDs."""
    fields = {"template": f"{template}.yml", "release": version}
    if record:
        fields["record"] = record
    return "https://github.com/riskregistry-ai/registry/issues/new?" + urlencode(fields)


def pattern_copy(catalog, copy):
    """Select editorial links and questions applicable to this release."""
    topics = {}
    questions = defaultdict(list)
    for key in copy.entries:
        if not key.startswith(("topic.", "question.")):
            continue
        match = re.fullmatch(r"(topic|question)\.r([0-9a-f]{4})(?:\.(\w+))?", key)
        if not match or (match[1] == "question") != bool(match[3]):
            raise ValueError(f"content.md: invalid pattern entry {key}")
        uid = "R-" + match[2].upper()
        if catalog.types.get(uid) != "Pattern":
            continue
        if match[1] == "topic":
            topics[uid] = copy.text(key)
            continue
        question, _, answer = copy.text(key).partition("\n\n")
        if not question.endswith("?") or not answer or "\n\n" in answer:
            raise ValueError(f"content.md: expected a question and one answer in {key}")
        if all(ref in catalog.records for ref in RR_ID.findall(answer)):
            questions[uid].append((match[3].replace("_", "-"), question, answer))
    return topics, questions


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
    # Public release copy may clarify a signed note. Leave the distribution intact.
    note_key = "release.notes_v" + re.sub(r"[.-]", "_", catalog.version)
    note = (
        copy.text(note_key) if note_key in copy.entries else catalog.manifest["notes"]
    )
    rules_toc = render_guide(
        re.sub(r"^# [^\n]+\n", "", catalog.guides["rules"], count=1)
    )[1]
    rule_targets = {
        match[1]: heading
        for heading in rules_toc
        if (match := re.match(r"^Rule (\d+)\b", heading["name"]))
    }

    @jinja2.pass_context
    def md_filter(context, text):
        return render_guide(
            text,
            rules=context.get("rule_targets"),
            spec=context.get("spec_href", ""),
        )[0]

    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(PACKAGE / "templates"),
        autoescape=True,
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters.update(
        md=md_filter,
        identifier=canonical_id,
        pretty=lambda s: str(s).replace("_", " ").replace("-", " "),
    )
    topics, questions = pattern_copy(catalog, copy)
    archive_prefix = "/releases/" + catalog.edition_version
    env.globals.update(
        framework_comparisons=load_comparisons(PACKAGE.parent / "comparisons", catalog),
        corpus_studies=load_studies(PACKAGE.parent / "studies", catalog),
        topics=topics,
        topic_guides=load_topics(PACKAGE.parent / "topics", catalog, topics, questions),
        questions=questions,
        rr=catalog,
        manifest=catalog.manifest,
        release_note=note,
        listed_releases={catalog.edition_version} | {row["release"] for row in official},
        populated_domains=sum(
            bool(catalog.descendants.get(d["id"])) for d in catalog.core["domains"]
        ),
        version=catalog.version,
        origin=args.origin,
        api=args.api_origin,
        text=copy.text,
        inline=copy.inline,
        block=copy.block,
        rule_targets=rule_targets,
        spec_href=args.origin + archive_prefix + "/spec",
        preview=preview,
        preview_key="beta" if catalog.prerelease else "preview",
        history=official,
        external=external,
        archive=archive_prefix,
        data="/data/" + catalog.version,
        rpath=record_path,
        epath=edition_path,
        npath=node_path,
        node_label=node_label,
        lpath=link_path,
        labels=lambda item: labels(item, copy.text),
        edition_names={
            key: copy.entries.get("short." + key, edition["name"])
            for key, edition in catalog.editions.items()
        },
        relation_label=lambda row: relation_label(row, copy.text),
        ordered=ordered,
        all_coverage_types=FIT,
        coverage_types=coverage_types,
        gap_summaries=gap_summaries,
        part_numbers=part_numbers,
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
        self.pages = {}
        self.rules = dict(env.globals["rule_targets"])
        self.spec = self.prefix + "/spec"
        self.guides = {}
        for name, source in rr.guides.items():
            # Each page supplies its own heading. Use the renderer's actual anchors.
            self.guides[name] = render_guide(
                re.sub(r"^# [^\n]+\n", "", source, count=1),
                rules=self.rules,
                spec="" if name == "rules" else self.spec,
            )

    def inline(self, key, **values):
        return link_rules_html(
            self.env.globals["inline"](key, **values), self.rules, self.spec
        )

    def block(self, key, **values):
        return link_rules_html(
            self.env.globals["block"](key, **values), self.rules, self.spec
        )

    def rule_links(self, value):
        """Resolve the numbers in a structured crosswalk rule citation."""
        links = []
        for number in re.findall(r"\d+", value):
            rule = self.rules.get(number)
            if not rule:
                return escape(value)
            links.append(
                Markup('<a href="{}#{}">{}</a>').format(
                    self.spec, rule["id"], rule["name"]
                )
            )
        return Markup(" · ").join(links) if links else escape(value)

    def _prose_chunk(self, text):
        pieces = []
        for is_link, chunk, href in iter_rule_segments(text, self.rules, self.spec):
            if is_link:
                pieces.append(Markup('<a href="{}">{}</a>').format(href, chunk))
            else:
                pieces.append(escape(chunk))
        return pieces

    def prose(self, text):
        pieces = []
        offset = 0
        for match in RR_ID.finditer(text):
            uid = match.group()
            if uid not in self.rr.records:
                continue
            pieces.extend(self._prose_chunk(text[offset : match.start()]))
            pieces.append(
                Markup('<a class="mono" href="{}">{}</a>').format(
                    self.prefix + record_path(uid), uid
                )
            )
            offset = match.end()
        pieces.extend(self._prose_chunk(text[offset:]))
        return Markup("").join(pieces)

    def page(
        self,
        path,
        title,
        template,
        section,
        payload,
        *,
        directory=False,
        issue_record=None,
        **context,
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
            meta=page_metadata(
                self.env.globals, self.prefix, path, template, title, context
            ),
            path=path,
            title=title,
            section=section,
            prefix=self.prefix,
            twin="/" + twin.relative_to(self.site).as_posix(),
            markdown=md_path(route),
            correction=issue_url(self.rr.version, "correction", issue_record),
            inline=self.inline,
            block=self.block,
            prose=self.prose,
            rule_links=self.rule_links,
            rule_targets=self.rules,
            spec_href=self.spec,
            **context,
        )
        page.write_text(output, encoding="utf-8")
        self.pages[route] = page

    def render(self):
        rr = self.rr
        release = rr.version
        text = self.text
        preview = self.env.globals["preview"]
        summary = {**rr.manifest, "notes": self.env.globals["release_note"]}
        if self.prefix:
            title = text(
                self.env.globals["preview_key"] + ".version"
                if preview
                else "common.release",
                version=release,
            )
            self.page("/", title, "release", "releases", summary)
        else:
            self.page("/", text("site.title"), "home", "", summary)
            listing = {
                "current": release if rr.prerelease or not preview else None,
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
        for topic in self.env.globals["topic_guides"].values():
            self.page(
                topic["path"],
                topic["title"],
                "topic",
                "browse",
                {"release": release, **topic},
                topic=topic,
                issue_record=topic["pattern"],
            )
        self.records()
        self.frameworks()
        self.comparison_pages()
        self.study_pages()
        self.guide_pages()
        self.project_pages()

    def project_pages(self):
        version = self.rr.version
        links = {
            "goal": self.text("common.goal"),
            "spec": self.prefix + "/spec",
            "frameworks": self.prefix + "/frameworks/",
            "methodology": self.prefix + "/methodology",
            "licensing": self.prefix + "/use/licensing",
            "governance": self.prefix + "/governance/",
            "charter": self.prefix + "/governance/#charter",
            "help": self.prefix + "/help/",
            "serve": self.prefix + "/help/#board",
            "process_mechanics": "https://processmechanics.com/",
            "biography": "https://processmechanics.com/about/",
            "model_monster": "https://modelmonster.ai/",
            "contributors": "https://github.com/riskregistry-ai/registry/blob/main/CONTRIBUTORS.md",
            "cc0": "https://creativecommons.org/publicdomain/zero/1.0/",
            "site_issues": "https://github.com/riskregistry-ai/site/issues/new",
            **{
                form: issue_url(version, form)
                for form in ("correction", "proposal", "crosswalk")
            },
        }
        for name, anchors in (
            ("about", ("purpose", "author", "support", "board")),
            ("governance", ("review", "charter", "participate")),
            (
                "help",
                (
                    "submit",
                    "correction",
                    "proposal",
                    "crosswalk",
                    "review",
                    "board",
                    "other",
                ),
            ),
        ):
            sections = [
                {
                    "id": anchor,
                    "title": self.text(f"{name}.{anchor}_title"),
                    "markdown": self.text(f"{name}.{anchor}", **links),
                }
                for anchor in anchors
            ]
            page = {
                "release": version,
                "title": self.text(f"{name}.title"),
                "intro": self.text(f"{name}.intro"),
                "sections": sections,
            }
            self.page(
                "/" + name,
                page["title"],
                "project",
                "about",
                page,
                directory=True,
                project=page,
                name=name,
                links=links,
            )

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
                issue_record=canonical_id(uid),
                item=item,
                kind=rr.types[uid],
                alternate_names=self.env.globals["aliases"].get(uid, []),
                pattern_questions=self.env.globals["questions"].get(uid, []),
                children=rr.children[uid],
                parents=rr.parents[uid],
                summaries=payload.get("child_links", []),
            )

    def comparison_pages(self):
        articles = self.env.globals["framework_comparisons"]
        if not articles:
            return
        highlights = [
            {
                "point": example["highlight"],
                "question": example["title"],
                "path": f"{self.prefix}{article['path']}/#{example['id']}",
            }
            for article in articles
            for example in article["examples"]
            if example["highlight"]
        ]
        self.page(
            "/compare",
            self.text("compare.title"),
            "comparisons",
            "frameworks",
            {
                "release": self.rr.version,
                "highlights": highlights,
                "comparisons": [
                    {
                        "path": self.prefix + article["path"],
                        "title": article["title"],
                        "intro": article["intro"],
                    }
                    for article in articles
                ],
            },
            directory=True,
            highlights=highlights,
        )
        for article in articles:
            self.page(
                article["path"],
                article["title"],
                "comparison",
                "frameworks",
                {
                    "release": self.rr.version,
                    **article,
                    "path": self.prefix + article["path"],
                },
                directory=True,
                article=article,
            )

    def study_pages(self):
        studies = self.env.globals["corpus_studies"]
        if not studies:
            return
        highlights = [
            {
                "point": case["highlight"],
                "question": case["title"],
                "path": f"{self.prefix}{study['path']}/#{case['id']}",
            }
            for study in studies
            for case in study["cases"]
            if case["highlight"]
        ]
        self.page(
            "/studies",
            self.text("studies.title"),
            "studies",
            "frameworks",
            {
                "release": self.rr.version,
                "highlights": highlights,
                "studies": [
                    {
                        "slug": study["slug"],
                        "path": self.prefix + study["path"],
                        "title": study["title"],
                        "short_title": study["short_title"],
                        "published": study["published"],
                        "baseline_release": study["baseline_release"],
                        "evaluated_release": study["evaluated_release"],
                        "license_label": study["license_label"],
                        "license_url": study["license_url"],
                        "intro": study["intro"],
                        "downloads": study["downloads"],
                    }
                    for study in studies
                ],
            },
            directory=True,
            highlights=highlights,
        )
        for study in studies:
            self.page(
                study["path"],
                study["title"],
                "study",
                "frameworks",
                {
                    "release": self.rr.version,
                    **study,
                    "path": self.prefix + study["path"],
                },
                directory=True,
                study=study,
                issue_record=study["slug"],
            )

    def frameworks(self):
        rr = self.rr
        reviewed = {
            key: bool(edition["nodes"]) and all(
                node["claims"] and all(
                    part["kind"] in {"covered", "uncovered", "excluded", "framing"}
                    for part in node["claims"]
                )
                for node in edition["nodes"]
            )
            for key, edition in rr.editions.items()
        }
        nist_keys = ("nist_rmf", "nist_aml")
        has_nist = all(key in rr.editions for key in nist_keys)
        if has_nist:
            self.page(
                "/frameworks/nist",
                self.text("nist.title"),
                "nist",
                "frameworks",
                {
                    "release": rr.version,
                    "editions": [
                        {
                            "id": key,
                            "name": rr.editions[key]["name"],
                            "url": self.prefix + edition_path(key),
                        }
                        for key in nist_keys
                    ],
                },
                directory=True,
                nist_keys=nist_keys,
            )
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
            has_nist=has_nist,
            reviewed_all=bool(reviewed) and all(reviewed.values()),
            item_count=sum(len(ed["nodes"]) for ed in rr.editions.values()),
        )
        for key, edition in rr.editions.items():
            short_name = self.env.globals["edition_names"][key]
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
                reviewed=reviewed[key],
                summary_text=edition_summary(self.text, edition),
                issue_record=key,
            )
            labels = Counter(node_label(key, n).casefold() for n in edition["nodes"])
            for node in edition["nodes"]:
                node_id = node["id"]
                label = node_label(key, node)
                ambiguous = labels[label.casefold()] > 1
                self.page(
                    node_path(key, node_id),
                    label,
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
                    ambiguous=ambiguous,
                    summary_text=node_summary(self.text, short_name, edition, node),
                    annotations=annotate(key, node),
                    parts=coverage_parts(key, node, rr.nodes),
                    issue_record=f"{key} / {node_id}",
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
                        ambiguous=ambiguous,
                        link=link,
                        item=rr.records[rid],
                        summary_text=link_summary(
                            self.text, short_name, edition, node, link, rr.records[rid]
                        ),
                        issue_record=f"{key} / {node_id} / {rid}",
                    )

    def guide_pages(self):
        rr = self.rr
        comparisons = {
            cls["id"]: [
                pattern
                for domain in rr.children[cls["id"]]
                for pattern in rr.children[domain["id"]]
                if len(rr.children[pattern["id"]]) > 1
            ]
            for cls in rr.core["classes"]
        }
        for path, title, key in (
            ("methodology", self.text("method.title"), "methodology"),
            ("spec", self.text("spec.title"), "rules"),
            ("decisions", self.text("decisions.title"), "decisions"),
            ("boundaries", self.text("boundaries.title"), "boundaries"),
        ):
            content = rr.guides[key]
            body, contents = self.guides[key]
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
                issue_record=title,
                comparisons=comparisons,
                rules=self.rules,
                content=body,
                contents=contents,
            )
        for path, title in (
            ("/use", self.text("use.title")),
            ("/use/walkthrough", self.text("walkthrough.title")),
            ("/use/faq", self.text("faq.title")),
            ("/use/licensing", self.text("nav.licensing")),
        ):
            payload = {
                "release": rr.version,
                "title": title,
                "citation": f"riskregistry:{self.env.globals['sample']['id']}@{rr.edition_version}",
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


def build(args, *, semantic_dir=None):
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
        env = environment(catalog, args, history_items(args.history, version), copy)
        # Earlier distributions predate the grant. Read only the verified, staged files.
        licensing = {"LICENSE.txt", "ADDITIONAL-PERMISSIONS.md"}
        env.globals["permissions"] = None
        if licensing.intersection(manifest["files"]):
            if not licensing.issubset(manifest["files"]):
                raise ValueError("Incomplete licensing files in the distribution")
            source = (release / "ADDITIONAL-PERMISSIONS.md").read_text(encoding="utf-8")
            # Retire this display exception with beta.02. Its signed download is unchanged.
            if version == "202701.1-beta.02":
                source = source.replace(
                    "© 2026 [AI Risk Registry Contributors]"
                    "(https://github.com/riskregistry-ai/registry/blob/main/CONTRIBUTORS.md)\n\n",
                    "",
                    1,
                )
            env.globals["permissions"] = render_guide(source, baselevel=2)[0]
        archive = site / "releases" / catalog.edition_version
        shutil.copytree(PACKAGE / "assets", archive / "assets")
        script = archive / "assets/registry.js"
        script.write_text(
            copy.javascript(script.read_text(encoding="utf-8")), encoding="utf-8"
        )
        search_dir = getattr(args, "search_dir", None) or SEARCH_DIR
        index = build_index(catalog, search_dir)
        env.globals["aliases"] = index["vocabulary"]["aliases"]
        write_json(archive / "search-index.json", index)
        if semantic_dir is not None:
            from .embeddings import build_vectors

            build_vectors(catalog, search_dir, semantic_dir)
        shutil.copyfile(archive / "search-index.json", site / "search-index.json")
        site_version = getattr(args, "site_version", None)
        env.globals["asset_version"] = site_version or preview_asset_version(archive)
        make_downloads(env, catalog, release)
        # Keep generated exports in the bundle. Link readers to the report
        # at its permanent address and the tables at the site's Git revision.
        revision = getattr(args, "generator", "")
        if not re.fullmatch(r"[0-9a-f]{40}", revision or ""):
            revision = "main"
        for study in env.globals["corpus_studies"]:
            files = study["downloads"]
            report = site / files["pdf"]
            report.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(release / files["pdf"], report)
            study["downloads"] = {
                key: f"/{path}" if key == "pdf" else
                f"https://raw.githubusercontent.com/riskregistry-ai/site/{revision}/{path}"
                for key, path in files.items()
            }
        pages = {}
        for prefix in ("", env.globals["archive"]):
            renderer = Renderer(site, env, catalog, prefix)
            renderer.render()
            if not prefix:
                write_crawler_files(site, args.origin, renderer.pages)
            pages.update(renderer.pages)
        write_documents(
            site, pages, args.origin, copy.text("common.release", version=version)
        )
        write_discovery(site, env)
        site.replace(dest)
    return version
