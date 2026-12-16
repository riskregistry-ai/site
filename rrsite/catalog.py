"""Load only the manifest-selected, digest-verified public distribution."""

import hashlib
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

from .versions import prerelease_url

TYPES = {
    "classes": "Class",
    "domains": "Domain",
    "patterns": "Pattern",
    "risks": "Risk",
}
PARENTS = {"domains": "class_id", "patterns": "domain_id", "risks": "pattern_id"}
# Stable direction keys. The publisher supplies the reader-facing wording.
EDGES = {
    "causes": ("causes", "caused_by"),
    "exploits": ("exploits", "exploited_by"),
    "enabled_by": ("enabled_by", "enables"),
}
FIT = ("full", "partial", "none", "out_of_scope")


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{path.name}: {error}") from error


def token(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise ValueError(f"Invalid release or edition identifier {value!r}")
    return value


def member(path):
    if (
        path.startswith("/")
        or "\\" in path
        or any(p in {"", ".", ".."} for p in path.split("/"))
    ):
        raise ValueError(f"Unsafe manifest path {path!r}")
    return Path(path)


def copy_release(source, destination, expected):
    """Stage the bytes we check. Render pages and all downloads from that snapshot."""
    manifest_path = source / "manifest.json"
    raw = manifest_path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("manifest.json differs from the requested release digest")
    manifest = json.loads(raw)
    version = token(manifest["release"])
    dest = destination / "data" / version
    dest.mkdir(parents=True)
    (dest / "manifest.json").write_bytes(raw)
    files = manifest["files"]
    for name, expected_hash in files.items():
        path = member(name)
        actual = source / path
        if (
            not actual.resolve().is_relative_to(source.resolve())
            or actual.is_symlink()
            or not actual.is_file()
        ):
            raise ValueError(f"{name} must be a file in this distribution")
        target = dest / path
        if target.exists():
            raise ValueError(f"Distribution member {name} collides with another record")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(actual, target)
        with target.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != expected_hash:
            raise ValueError(f"Digest mismatch for {name}")
    if "registry.zip" not in files:
        raise ValueError("manifest.json must list registry.zip")
    return dest, manifest


def history_items(history, version):
    if history is None:
        return []
    if not (history / "data").is_dir():
        raise ValueError(f"No prior release directory in {history}")
    out = []
    for path in (history / "data").glob("*/manifest.json"):
        item = read_json(path)
        previous = token(item["release"])
        if previous != path.parent.name:
            raise ValueError(f"Wrong release directory for {previous}")
        if previous != version:
            out.append({"release": previous, "date": item["date"]})
    return sorted(out, key=lambda row: (row["date"], row["release"]), reverse=True)


def canonical_id(uid):
    """Present class codes in the same reader-facing notation as their descendants."""
    return f"R-{uid}000" if uid in ("1", "2", "3", "4") else uid


def record_path(uid):
    return "/" + canonical_id(uid)


def edition_path(key):
    return "/frameworks/" + token(key)


def node_path(key, uid):
    if not uid or uid in (".", "..") or any(c in uid for c in "/\\\x00"):
        raise ValueError(f"Unaddressable node ID {uid!r}")
    return edition_path(key) + "/" + quote(uid, safe="._-()")


def link_path(key, uid, risk_id):
    return node_path(key, uid) + record_path(risk_id)


# Edition title formats with an identifier already shown alongside the title.
# The key prefix is the part of the machine ID absent from the printed number.
NODE_TITLES = {
    "asd_aa": {"": "ASD AA"},
    "iso_42001": {
        "clause_": "ISO/IEC 42001:2023, Clause",
        "": "ISO/IEC 42001:2023, Control",
    },
}


def node_label(edition_id, node):
    """Return the title for views that already show the node ID."""
    name = node["name"]
    for key, label in NODE_TITLES.get(edition_id, {}).items():
        if not node["id"].startswith(key):
            continue
        prefix = f"{label} {node['id'].removeprefix(key)} ("
        if name.startswith(prefix) and name.endswith(")"):
            return name[len(prefix) : -1].strip() or name
    return name


def summary(node):
    return {key: node[key] for key in ("id", "name", "fit")}


class Catalog:
    """Derive navigation and reverse links once from the selected records."""

    def __init__(self, root, manifest):
        self.manifest = manifest
        self.version = manifest["release"]
        self.prerelease = prerelease_url(self.version)
        self.core = read_json(root / "core.json")
        self.guides = {
            k: (root / "guidance" / (k + ".md")).read_text(encoding="utf-8")
            for k in ("rules", "methodology", "decisions")
        }
        examples = re.search(
            r"^### Worked boundary checks\s*\n(.*?)(?=^#{1,3} |\Z)",
            self.guides["rules"],
            re.MULTILINE | re.DOTALL,
        )
        self.guides["boundaries"] = examples[1].strip() if examples else ""
        self.records = {}
        self.children = defaultdict(list)
        self.parents = {}
        self.types = {}
        self.descendants = defaultdict(list)
        self.edges = defaultdict(list)
        self.editions = {}
        self.nodes = {}
        self.mappings = defaultdict(list)
        self.index = []
        for collection, kind in TYPES.items():
            for item in self.core[collection]:
                uid = item["id"]
                if (
                    not re.fullmatch(
                        r"R-[0-9A-F]{4}(?:\.[0-9A-F]{3})?", canonical_id(uid)
                    )
                    or uid in self.records
                ):
                    raise ValueError(f"Invalid or repeated ID in core.json: {uid!r}")
                self.records[uid] = item
                self.types[uid] = kind
                self.parents[uid] = []
                if collection in PARENTS:
                    parent = item[PARENTS[collection]]
                    self.children[parent].append(item)
                    self.parents[uid] = self.parents[parent] + [self.records[parent]]
                    if kind == "Risk":
                        for ancestor in self.parents[uid]:
                            self.descendants[ancestor["id"]].append(item)
                self.index.append(
                    {
                        "id": canonical_id(uid),
                        "name": item["name"],
                        "kind": kind,
                        "url": record_path(uid),
                        "description": item["description"],
                        "text": " ".join(
                            str(item.get(k) or "")
                            for k in (
                                "concern",
                                "control",
                                "object_of_control",
                                "protected_subject",
                                "protective_regime",
                            )
                        ),
                    }
                )
        for edge in self.core["relationships"]:
            for direction, (uid, other) in enumerate(
                ((edge["source"], edge["target"]), (edge["target"], edge["source"]))
            ):
                if uid not in self.records or other not in self.records:
                    raise ValueError(
                        f"Unknown relationship endpoint {uid!r} or {other!r}"
                    )
                self.edges[uid].append(
                    (
                        EDGES[edge["relationship_type"]][direction],
                        self.records[other],
                        edge,
                    )
                )
        for key in manifest["editions"]:
            edition = read_json(root / "crosswalks" / token(key) / "edition.json")
            if (
                edition["id"] != key
                or edition["core"] != manifest["core"]
                or key in self.editions
            ):
                raise ValueError(
                    f"Edition {key} does not match the selected public release"
                )
            self.add_edition(edition)

    def add_edition(self, edition):
        key = edition["id"]
        counts = Counter()
        linked = set()
        self.index.append(
            {
                "id": key,
                "kind": "Framework",
                "name": edition["name"],
                "url": edition_path(key),
                "description": edition["axis"],
            }
        )
        for node in edition["nodes"]:
            uid = node["id"]
            label = node_label(key, node)
            counts[node["fit"]] += 1
            self.nodes[(key, uid)] = node
            self.index.append(
                {
                    "id": uid,
                    "kind": "Node",
                    "name": label,
                    "url": node_path(key, uid),
                    "description": edition["name"],
                    "text": key if label == node["name"] else f"{key} {node['name']}",
                }
            )
            for mapping in node["mappings"]:
                rid = mapping["risk_id"]
                if self.types.get(rid) != "Risk":
                    raise ValueError(f"Unknown risk {rid} at {key} {uid}")
                linked.add(rid)
                self.mappings[rid].append((key, uid, mapping))
        self.editions[key] = {**edition, "counts": counts, "risk_count": len(linked)}

    def edition_ids(self, uid):
        return sorted({key for key, _, _ in self.mappings[uid]})

    def pattern_links(self, uid):
        """A summary of links held by children, never a pattern-level mapping."""
        grouped = defaultdict(list)
        for risk in self.descendants[uid]:
            for key, node, _ in self.mappings[risk["id"]]:
                grouped[(key, node)].append(risk["id"])
        return [
            {"edition": k, "node": n, "risks": ids}
            for (k, n), ids in sorted(grouped.items())
        ]

    def public_record(self, item):
        uid = item["id"]
        result = {"release": self.version, **item}
        if self.types[uid] == "Risk":
            result["relationships"] = [edge for _, _, edge in self.edges[uid]]
            result["links"] = [
                {
                    "edition": key,
                    "node": node,
                    "relation": link["relation"],
                    "basis": link["basis"],
                    "secondary": link["secondary"],
                    "url": link_path(key, node, uid),
                }
                for key, node, link in self.mappings[uid]
            ]
        else:
            result["children"] = [child["id"] for child in self.children[uid]]
            if self.types[uid] == "Pattern":
                result["child_links"] = self.pattern_links(uid)
        return result
