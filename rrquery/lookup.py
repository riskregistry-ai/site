"""One implementation of each public read, shared by HTTP and MCP."""

from __future__ import annotations

import logging
import re
from collections import deque
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from rrsite.catalog import Catalog, canonical_id, node_path, read_json, record_path

from .search import ranked_risks

Limit = Annotated[int, Field(ge=1, le=100)]
Offset = Annotated[int, Field(ge=0, le=100000)]
Depth = Annotated[int, Field(ge=1, le=3)]
Text = Annotated[str, Field(max_length=200)]
Identifier = Annotated[str, Field(min_length=1, max_length=160)]
Release = Annotated[str, Field(max_length=32)]
Rule = Annotated[int, Field(ge=1, le=10)]


class Missing(LookupError):
    """A requested public record or release is not available."""


def identifier(catalog, raw):
    key = raw.upper().removeprefix("RISKREGISTRY:")
    if re.fullmatch(r"R-[1-4]000", key):
        key = key[2]
    if key not in catalog.records:
        raise Missing(f"Unknown record {raw}")
    return key


def overview(row):
    return {"id": canonical_id(row["id"]), "name": row["name"], "status": row["status"]}


def page(items, limit, offset):
    return {
        "results": items[offset : offset + limit],
        "total": len(items),
        "offset": offset,
    }


class Lookup:
    def __init__(self, root: Path, active: str, origin: str):
        self.catalogs = {}
        self.search_index = {}
        self.origin = origin.rstrip("/")
        for path in sorted((root / "data").glob("*/manifest.json")):
            manifest = read_json(path)
            if manifest["release"] != path.parent.name:
                raise ValueError("Mismatched release directory")
            version = manifest["release"]
            catalog = Catalog(path.parent, manifest)
            self.catalogs[version] = catalog
            index = read_json(
                root / "releases" / catalog.edition_version / "search-index.json"
            )
            if index["release"] != version:
                raise ValueError("Mismatched search index release")
            self.search_index[version] = index
        self.current = self.catalogs[active]
        self.semantic = {}
        folder = root.parent / "service" / "semantic"
        if folder.is_dir():
            try:
                from .semantic import Encoder, VectorIndex
            except ImportError:
                logging.getLogger(__name__).warning(
                    "MiniLM dependencies unavailable. Using lexical search only.",
                    exc_info=True,
                )
            else:
                encoder = Encoder(folder)
                for version in self.catalogs:
                    vectors = folder / f"{version}.npz"
                    if vectors.exists():
                        self.semantic[version] = VectorIndex(encoder, vectors)

    def version(self, release):
        if release is None or release == self.current.edition_version:
            return self.current
        if release not in self.catalogs:
            raise Missing(f"Unavailable release {release}")
        return self.catalogs[release]

    def url(self, c, path=""):
        return f"{self.origin}/releases/{c.edition_version}{path}"

    def answer(self, c, path, **data):
        if c.prerelease:
            data["prerelease"] = c.prerelease
        return {**data, "release": c.version, "citation": self.url(c, path)}

    def releases(self, release: Release | None = None) -> dict:
        """List available releases and identify the selected version."""
        c = self.version(release)
        return self.answer(
            c,
            "",
            releases=[
                {
                    "release": v,
                    "date": c2.manifest["date"],
                    "core": c2.manifest["core"],
                    "url": self.url(c2),
                }
                for v, c2 in reversed(self.catalogs.items())
            ],
        )

    def get_record(self, id: Identifier, release: Release | None = None) -> dict:
        """Resolve an identifier to its description, identity, relationships and framework links."""
        c = self.version(release)
        key = identifier(c, id)
        result = c.public_record(c.records[key])
        for link in result.get("links", []):
            link["url"] = self.url(c, link["url"])
        return self.answer(c, record_path(key), **result)

    def browse(
        self,
        parent: Identifier | None = None,
        limit: Limit = 25,
        offset: Offset = 0,
        release: Release | None = None,
    ) -> dict:
        """List the classes, or the immediate children of a class, domain or pattern."""
        c = self.version(release)
        key = identifier(c, parent) if parent else None
        rows = c.children.get(key, []) if key else c.core["classes"]
        result = [
            {**overview(r), "url": self.url(c, record_path(r["id"]))} for r in rows
        ]
        return self.answer(
            c, record_path(key) if key else "/browse", **page(result, limit, offset)
        )

    def search(
        self,
        q: Text = "",
        class_id: Literal["1", "2", "3", "4"] | None = None,
        edition: Identifier | None = None,
        status: Literal["active", "deprecated"] | None = None,
        limit: Limit = 20,
        offset: Offset = 0,
        release: Release | None = None,
    ) -> dict:
        """Search risks by ID, name, pattern, keywords or incident description. Related suggestions carry similar=true."""
        c = self.version(release)
        if edition and edition not in c.editions:
            raise Missing(f"Unavailable edition {edition}")
        allowed = None
        if class_id or status or edition:
            allowed = {
                risk["id"]
                for risk in c.core["risks"]
                if (not class_id or risk["id"][2] == class_id)
                and (not status or risk["status"] == status)
                and (not edition or edition in c.edition_ids(risk["id"]))
            }
        results = []
        for item in ranked_risks(
            self.search_index[c.version],
            q,
            semantic=self.semantic.get(c.version),
            allowed=allowed,
        ):
            row = overview(c.records[item["id"]])
            row["url"] = self.url(c, item["url"])
            if item.get("similar"):
                row["similar"] = True
            results.append(row)
        return self.answer(c, "/browse", **page(results, limit, offset))

    def relationships(
        self,
        id: Identifier,
        direction: Literal["outgoing", "incoming", "both"] = "both",
        depth: Depth = 1,
        relationship_type: Literal["causes", "exploits", "enabled_by"] | None = None,
        limit: Limit = 50,
        release: Release | None = None,
    ) -> dict:
        """Traverse incident edges in breadth-first order. The returned explanations are illustrative."""
        c = self.version(release)
        start = identifier(c, id)
        queue = deque([(start, 0)])
        seen = {start}
        edges = set()
        result = []
        while queue:
            key, distance = queue.popleft()
            for _, other, edge in c.edges.get(key, []):
                if (
                    direction == "incoming"
                    and edge["target"] != key
                    or direction == "outgoing"
                    and edge["source"] != key
                ):
                    continue
                if relationship_type and edge["relationship_type"] != relationship_type:
                    continue
                edge_id = (edge["source"], edge["target"], edge["relationship_type"])
                if edge_id in edges:
                    continue
                if len(result) == limit:
                    return self.answer(
                        c, record_path(start), relationships=result, truncated=True
                    )
                edges.add(edge_id)
                result.append({**edge, "distance": distance + 1})
                uid = other["id"]
                if distance + 1 < depth and uid not in seen:
                    seen.add(uid)
                    queue.append((uid, distance + 1))
        return self.answer(c, record_path(start), relationships=result, truncated=False)

    def rules(
        self,
        section: Rule | None = None,
        guide: Literal["rules", "methodology", "decisions", "boundaries"] = "rules",
        release: Release | None = None,
    ) -> dict:
        """Read a numbered placement rule, a boundary guide, methodology or decisions."""
        c = self.version(release)
        if guide != "rules" and section:
            raise ValueError("Section numbers apply to rules only")
        text = c.guides[guide]
        if section:
            match = re.search(
                rf"^## Rule {section}\b.*?(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
            )
            if not match:
                raise Missing(f"Unknown rule {section}")
            text = match[0].strip()
        return self.answer(c, "/spec" if guide == "rules" else "/" + guide, text=text)

    def editions(self, release: Release | None = None) -> dict:
        """List selected crosswalk editions, their revision IDs and coverage counts."""
        c = self.version(release)
        return self.answer(
            c,
            "/frameworks",
            editions=[
                {
                    k: e[k]
                    for k in (
                        "id",
                        "name",
                        "url",
                        "revision",
                        "axis",
                        "counts",
                        "risk_count",
                    )
                }
                for e in c.editions.values()
            ],
        )

    def get_node(
        self,
        edition: Identifier,
        node: Identifier,
        limit: Limit = 25,
        offset: Offset = 0,
        release: Release | None = None,
    ) -> dict:
        """Inspect one framework node and the rationale, extent and direction of its mappings."""
        c = self.version(release)
        record = c.nodes.get((edition, node))
        if not record:
            raise Missing(f"Unknown node {edition}/{node}")
        data = {k: v for k, v in record.items() if k not in ("mappings", "dropped")}
        data["mappings"] = record["mappings"][offset : offset + limit]
        data["total"] = len(record["mappings"])
        data["dropped"] = record.get("dropped", [])[offset : offset + limit]
        data["total_dropped"] = len(record.get("dropped", []))
        return self.answer(c, node_path(edition, node), edition=edition, **data)
