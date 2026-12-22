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


def study_adjudication_rows(rr, study, origin):
    for row in study["adjudications"]:
        uid = row["risk_id"]
        yield (
            study["evaluated_release"],
            rr.version,
            row["case_id"],
            row["outcome"],
            uid,
            row["risk_name"],
            row["mit_risk_ids"],
            row["mit_mitigation_ids"],
            row["primary_sources"],
            " ".join(ref["url"] for ref in row["references"] if ref["url"]),
            row["summary"],
            origin + record_path(uid) if uid else "",
        )


def study_subdomain_rows(study):
    for row in study["subdomains"]:
        yield (
            row["code"],
            row["risk_label"],
            row["mitigation_label"],
            row["risks"],
            row["mitigations"],
            "" if row["combinations"] is None else row["combinations"],
        )


def study_source_rows(study):
    for row in study["sources"]:
        yield (
            row["mitigation_ref"],
            row["risk_ref"],
            row["status"],
            row["basis"],
            row["mitigation_title"],
            row["risk_title"],
        )


def write_csv_exports(rr, directory, origin, studies=()):
    def write(filename, columns, rows):
        if filename in rr.manifest["files"]:
            return
        target = directory / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        # Include a UTF-8 signature for spreadsheets that otherwise assume ANSI.
        with target.open("x", encoding="utf-8-sig", newline="") as out:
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
    for study in studies:
        files = study["downloads"]
        write(
            files["adjudications"],
            "evaluated_release site_release case_id outcome risk_id risk_name "
            "mit_risk_ids mit_mitigation_ids primary_sources source_urls summary url",
            study_adjudication_rows(rr, study, origin),
        )
        write(
            files["subdomains"],
            "code risk_label mitigation_label risks mitigations combinations",
            study_subdomain_rows(study),
        )
        write(
            files["sources"],
            "mitigation_ref risk_ref status basis mitigation_title risk_title",
            study_source_rows(study),
        )
