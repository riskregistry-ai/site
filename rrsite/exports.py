"""Flat CSV views of the same verified records used to build the site."""

import csv

from .catalog import canonical_id, link_path, node_label, record_path
from .frameworks import ordered


def risk_rows(rr, origin):
    for risk in rr.core["risks"]:
        uid = risk["id"]
        group, domain, pattern = rr.parents[uid]
        yield (
            rr.version,
            uid,
            risk["name"],
            canonical_id(group["id"]),
            group["name"],
            domain["id"],
            domain["name"],
            pattern["id"],
            pattern["name"],
            risk["description"],
            risk.get("control"),
            risk.get("object_of_control"),
            risk.get("protective_regime"),
            risk.get("protected_subject"),
            risk["concern"],
            risk["status"],
            risk.get("superseded_by"),
            origin + record_path(uid),
        )


def relationship_rows(rr, origin):
    # The navigation index has both directions. Export each published edge once.
    for edge in rr.core["relationships"]:
        source, target = edge["source"], edge["target"]
        yield (
            rr.version,
            source,
            rr.records[source]["name"],
            edge["relationship_type"],
            target,
            rr.records[target]["name"],
            edge["note"],
            origin + record_path(source),
            origin + record_path(target),
        )


def mapping_rows(rr, edition, origin):
    key = edition["id"]
    for node in ordered(edition["nodes"]):
        for link in node["mappings"]:
            uid = link["risk_id"]
            yield (
                rr.version,
                key,
                edition["name"],
                edition["revision"],
                node["id"],
                node_label(key, node),
                node["axis"],
                node["fit"],
                uid,
                rr.records[uid]["name"],
                link["relation"],
                link["basis"],
                link["secondary"],
                link["named_example"],
                link["rationale"],
                origin + link_path(key, node["id"], uid),
            )


def write_csv_exports(rr, directory, origin):
    def write(filename, columns, rows):
        if filename in rr.manifest["files"]:
            return
        # Include a UTF-8 signature for spreadsheets that otherwise assume ANSI.
        with (directory / filename).open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(columns.split())
            writer.writerows(rows)

    write(
        "risks.csv",
        "release risk_id risk_name class_id class_name domain_id domain_name "
        "pattern_id pattern_name description control object_of_control "
        "protective_regime protected_subject concern status superseded_by url",
        risk_rows(rr, origin),
    )
    write(
        "relationships.csv",
        "release source_id source_name relationship_type target_id target_name "
        "note source_url target_url",
        relationship_rows(rr, origin),
    )
    for key, edition in rr.editions.items():
        write(
            f"crosswalks/{key}/mappings.csv",
            "release edition_id edition_name edition_revision node_id node_name "
            "node_axis node_coverage risk_id risk_name relation basis secondary "
            "named_example rationale url",
            mapping_rows(rr, edition, origin),
        )
