"""Page titles, summaries and linked data for the static HTML views."""

from .catalog import canonical_id, edition_path, node_path, record_path
from .frameworks import node_reference


def founder(text, base):
    return {
        "@type": "Person",
        "name": text("meta.founder"),
        "url": base + "/about#author",
    }


def dataset(values, base, description):
    rr = values["rr"]
    text = values["text"]
    root = values["origin"] + values["data"] + "/"
    formats = {
        "registry.zip": "application/zip",
        "core.json": "application/json",
        "registry.pdf": "application/pdf",
        "registry.md": "text/markdown",
        "risks.csv": "text/csv",
        "relationships.csv": "text/csv",
    }
    for key in rr.editions:
        formats[f"crosswalks/{key}/edition.json"] = "application/json"
        formats[f"crosswalks/{key}/mappings.csv"] = "text/csv"
    result = {
        "@type": "Dataset",
        "@id": base + "/data#dataset",
        "url": base + "/data",
        "name": text("site.title"),
        "version": rr.version,
        "description": description,
        "creator": [
            founder(text, base),
            {
                "@type": "Organization",
                "name": text("meta.contributors"),
                "url": "https://github.com/riskregistry-ai/registry/blob/main/CONTRIBUTORS.md",
            },
        ],
        "isAccessibleForFree": True,
        "distribution": [
            {"@type": "DataDownload", "contentUrl": root + path, "encodingFormat": mime}
            for path, mime in formats.items()
        ],
    }
    if values["permissions"]:
        result["license"] = "https://creativecommons.org/licenses/by-nc/4.0/"
        result["usageInfo"] = base + "/use/licensing"
    return result


def page_metadata(values, prefix, path, template, title, context):
    """Use the same release, visible labels and route as the document body."""
    text = values["text"]
    site = text("site.title")
    origin = values["origin"]
    base = origin + prefix
    url = base + path
    website = {"@id": origin + "/#website"}
    page = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "url": url,
        "isPartOf": website,
    }
    parents = []
    name = title
    if path == "/":
        page["mainEntity"] = {
            "@type": "DefinedTermSet",
            "@id": base + "/#taxonomy",
            "name": site,
            "url": url,
        }
    if template == "home":
        name = text("meta.home_title", site=site)
        description = text("meta.home")
        website.update(
            {
                "@type": "WebSite",
                "name": site,
                "url": url,
                "publisher": {
                    "@type": "Organization",
                    "@id": origin + "/#organization",
                    "name": site,
                    "url": url,
                    "logo": origin + values["archive"] + "/assets/mark.png",
                    "sameAs": "https://github.com/riskregistry-ai",
                },
            }
        )
    elif template == "topic":
        description = context["topic"]["intro"]
        parents = [(text("nav.browse"), "/browse")]
        page["@type"] = "CollectionPage"
    elif template == "record":
        item = context["item"]
        uid = canonical_id(item["id"])
        name = f"{title} ({uid})"
        description = item["description"]
        page["mainEntity"] = {
            "@type": "DefinedTerm",
            "termCode": uid,
            "name": title,
            "description": description,
            "url": url,
            "inDefinedTermSet": base + "/#taxonomy",
        }
        if aliases := context["alternate_names"]:
            page["mainEntity"]["alternateName"] = aliases
            # Keep acronyms intact and use only the preferred alias in the title.
            alias = " ".join(
                word
                if word in {"and", "in", "of", "to"}
                else word[:1].upper() + word[1:]
                for word in aliases[0].split()
            )
            name = f"{title} ({alias}) · {uid}"
        parents = [(text("nav.browse"), "/browse")]
        parents.extend((p["name"], record_path(p["id"])) for p in context["parents"])
    elif template == "nist":
        parents = [(text("nav.frameworks"), "/frameworks")]
        description = text("meta.nist")
    elif template in ("comparisons", "comparison"):
        parents = [(text("nav.frameworks"), "/frameworks")]
        description = text("compare.intro")
        if template == "comparison":
            article = context["article"]
            description = article["intro"]
            parents.append((text("compare.title"), "/compare"))
            page["mainEntity"] = {
                "@type": "Article",
                "headline": title,
                "description": description,
                "url": url,
                "citation": [
                    base + edition_path(article[side]["id"])
                    for side in ("left", "right")
                ],
            }
    elif template in ("studies", "study"):
        parents = [(text("nav.frameworks"), "/frameworks")]
        description = text("studies.intro")
        if template == "study":
            study = context["study"]
            description = study["intro"]
            parents.append((text("studies.title"), "/studies"))
            page["mainEntity"] = {
                "@type": "ScholarlyArticle",
                "headline": title,
                "description": description,
                "datePublished": study["published"],
                "license": study["license_url"],
                "url": url,
                "author": [
                    founder(text, base),
                    {
                        "@type": "Organization",
                        "name": text("meta.contributors"),
                        "url": "https://github.com/riskregistry-ai/registry/blob/main/CONTRIBUTORS.md",
                    },
                ],
                "isBasedOn": [
                    {
                        "@type": "Dataset",
                        "name": item["label"],
                        "url": item["url"],
                    }
                    for item in study["source_links"]
                ],
            }
    elif template in ("edition", "node", "link"):
        edition = context["edition"]
        key = edition["id"]
        description = context["summary_text"]
        parents = [(text("nav.frameworks"), "/frameworks")]
        if template == "edition":
            name = text("meta.edition_title", edition=title)
        else:
            parents.append((edition["name"], edition_path(key)))
            node = context["node"]
            short = values["edition_names"][key]
            name = node_reference(short, edition, node, text, include_label=False)
            if template == "node" and not name.endswith(title):
                name += " · " + title
            if context["ambiguous"] and node["id"] not in name:
                name += f" ({node['id']})"
            if template == "link":
                parents.append((node["id"], node_path(key, node["id"])))
                risk = context["item"]
                name = text(
                    "meta.mapping_title",
                    reference=name,
                    id=risk["id"],
                    risk=risk["name"],
                )
    elif template == "project":
        description = context["project"]["intro"]
        if path == "/about":
            page["@type"] = "AboutPage"
            page["mainEntity"] = {
                "@type": "Organization",
                "@id": origin + "/#organization",
                "name": site,
                "founder": founder(text, base),
            }
    elif template == "release" and prefix:
        description = values["release_note"]
    elif path == "/use/licensing" and not values["permissions"]:
        description = text("licensing.release")
    else:
        key = "missing" if template == "missing" else path.rsplit("/", 1)[-1]
        description = text("meta." + key)
        if template == "data":
            page["mainEntity"] = dataset(values, base, description)

    if parents:
        page["breadcrumb"] = {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i,
                    "name": label,
                    "item": base + route,
                }
                for i, (label, route) in enumerate([*parents, (name, path)], 1)
            ],
        }
    if template != "home" and not name.endswith(site):
        name += " · " + site
    if prefix and path != "/":
        name += " · " + values["version"]
    page["name"] = name
    page["description"] = description
    return page
