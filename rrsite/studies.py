"""Load and validate corpus-correspondence studies against a public release."""

import csv
import re
from pathlib import Path

from .content import SiteCopy, external

RR_ID = re.compile(r"(?<![\w.-])R-[0-9A-F]{4}(?:\.[0-9A-F]{3})?(?![\w-]|\.\d)")
FULL_RR_ID = re.compile(r"^R-[0-9A-F]{4}(?:\.[0-9A-F]{3})?$")

REQUIRED_KEYS = (
    "slug",
    "title",
    "short_title",
    "published",
    "baseline_release",
    "evaluated_release",
    "license_url",
    "license_label",
    "expected_totals",
    "required_records",
    "source_links",
    "intro",
    "why_study",
    "methodology",
    "screening_intro",
    "screening_rows",
    "screening_caveat",
    "bridging",
    "correspondence_rows",
    "adjudications_intro",
    "subdomains_intro",
    "sources_intro",
    "attribution",
)

TOTAL_KEYS = {"risks", "mitigations", "combinations", "adjudications", "sources"}
ADJUDICATION_COLUMNS = [
    "case_id",
    "outcome",
    "risk_id",
    "mit_risk_ids",
    "mit_mitigation_ids",
    "primary_sources",
    "summary",
]
SUBDOMAIN_COLUMNS = [
    "code",
    "risk_label",
    "mitigation_label",
    "risks",
    "mitigations",
    "combinations",
]
SOURCE_COLUMNS = [
    "mitigation_ref",
    "risk_ref",
    "status",
    "basis",
    "mitigation_title",
    "risk_title",
]
OUTCOMES = {"minted", "revised", "held", "closed"}
SOURCE_STATUSES = {"shared", "edition conflict", "different"}


def _nonneg_int(raw, label, *, allow_empty=False):
    value = raw.strip()
    if value == "":
        if allow_empty:
            return None
        raise ValueError(f"Expected integer for {label}, got empty value")
    cleaned = value.replace(",", "")
    if not cleaned.isdigit():
        raise ValueError(f"Expected non-negative integer for {label}, got {raw!r}")
    return int(cleaned)


def _read_csv(path, expected_columns):
    if not path.is_file():
        raise ValueError(f"Missing required CSV {path.name}")
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != expected_columns:
            raise ValueError(
                f"{path.name}: expected columns {expected_columns}, got {reader.fieldnames}"
            )
        rows = []
        for index, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"{path.name}:{index}: malformed CSV row width")
            rows.append({k: v.strip() for k, v in row.items()})
        return rows


def _parse_totals(raw):
    totals = {}
    for token in raw.split():
        key, sep, value = token.partition("=")
        if not sep or key in totals or key not in TOTAL_KEYS:
            raise ValueError(f"Invalid expected_totals token {token!r}")
        totals[key] = _nonneg_int(value, f"expected_totals.{key}")
    if set(totals) != TOTAL_KEYS:
        missing = sorted(TOTAL_KEYS - set(totals))
        raise ValueError(f"Missing expected_totals keys: {', '.join(missing)}")
    return totals


def _parse_source_links(raw):
    items = []
    for line in raw.splitlines():
        label, sep, url = line.partition("|")
        label, url = label.strip(), url.strip()
        if not sep or not label or not external(url):
            raise ValueError(f"Invalid source_links row {line!r}")
        items.append({"label": label, "url": url})
    if not items:
        raise ValueError("Expected at least one source_links entry")
    return items


def _parse_screening_rows(raw, totals):
    rows = []
    risk_sum = 0
    mitigation_sum = 0
    for line in raw.splitlines():
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 4 or not parts[0] or not parts[3]:
            raise ValueError(f"Invalid screening_rows entry {line!r}")
        risks = _nonneg_int(parts[1], f"screening_rows.{parts[0]}.risks")
        mitigations = _nonneg_int(parts[2], f"screening_rows.{parts[0]}.mitigations")
        risk_sum += risks
        mitigation_sum += mitigations
        rows.append(
            {
                "category": parts[0],
                "risks": risks,
                "mitigations": mitigations,
                "description": parts[3],
            }
        )
    if risk_sum != totals["risks"] or mitigation_sum != totals["mitigations"]:
        raise ValueError(
            f"screening_rows sums ({risk_sum}, {mitigation_sum}) do not match "
            f"expected_totals ({totals['risks']}, {totals['mitigations']})"
        )
    return rows


def _parse_correspondence_rows(raw):
    rows = []
    for line in raw.splitlines():
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 2 or not all(parts):
            raise ValueError(f"Invalid correspondence_rows entry {line!r}")
        rows.append(
            {
                "subject": parts[0],
                "pairs": _nonneg_int(parts[1].replace(",", ""), "pairs"),
            }
        )
    if not rows:
        raise ValueError("Expected at least one correspondence_rows entry")
    return rows


def _parse_cases(copy):
    cases = []
    for key in copy.entries:
        if not key.startswith("case."):
            continue
        slug = key.split(".", 1)[1]
        if "." in slug:
            raise ValueError(f"Invalid case key {key!r}")
        title, _, body = copy.text(key).partition("\n\n")
        if not title or not body:
            raise ValueError(f"Expected a heading and explanation in {key}")
        records_key = "records." + slug
        if records_key not in copy.entries:
            raise ValueError(f"Missing {records_key} for {key}")
        record_ids = copy.text(records_key).split()
        if not record_ids:
            raise ValueError(f"Expected at least one record in {records_key}")
        for uid in record_ids:
            if not FULL_RR_ID.fullmatch(uid):
                raise ValueError(f"Invalid risk ID {uid!r} in {records_key}")
        cases.append(
            {
                "id": slug,
                "title": title,
                "body": body,
                "record_ids": record_ids,
                "highlight": copy.entries.get("highlight." + slug),
            }
        )
    if not cases:
        raise ValueError("Expected at least one worked case")
    return cases


def _validate_adjudications(rows, totals):
    if len(rows) != totals["adjudications"]:
        raise ValueError(
            f"adjudications.csv: expected {totals['adjudications']} rows, got {len(rows)}"
        )
    seen = set()
    for row in rows:
        cid = row["case_id"]
        if not cid or cid in seen:
            raise ValueError(f"adjudications.csv: missing or duplicate case_id {cid!r}")
        seen.add(cid)
        outcome = row["outcome"]
        if outcome not in OUTCOMES:
            raise ValueError(f"adjudications.csv: invalid outcome {outcome!r}")
        uid = row["risk_id"]
        if outcome in {"minted", "revised"}:
            if not FULL_RR_ID.fullmatch(uid):
                raise ValueError(
                    f"adjudications.csv:{cid}: expected risk_id for {outcome}, got {uid!r}"
                )
        elif uid:
            raise ValueError(
                f"adjudications.csv:{cid}: unexpected risk_id {uid!r} for {outcome}"
            )
        if not row["primary_sources"] or not row["summary"]:
            raise ValueError(f"adjudications.csv:{cid}: missing sources or summary")


def _validate_subdomains(rows, totals):
    parsed = []
    risk_sum = 0
    mitigation_sum = 0
    comb_sum = 0
    for index, row in enumerate(rows, 2):
        risks = _nonneg_int(row["risks"], f"subdomains.csv:{index}.risks")
        mitigations = _nonneg_int(
            row["mitigations"], f"subdomains.csv:{index}.mitigations"
        )
        combinations = _nonneg_int(
            row["combinations"],
            f"subdomains.csv:{index}.combinations",
            allow_empty=True,
        )
        risk_sum += risks
        mitigation_sum += mitigations
        if combinations is not None:
            comb_sum += combinations
        parsed.append(
            {
                "code": row["code"],
                "risk_label": row["risk_label"],
                "mitigation_label": row["mitigation_label"],
                "risks": risks,
                "mitigations": mitigations,
                "combinations": combinations,
            }
        )
    if (
        risk_sum != totals["risks"]
        or mitigation_sum != totals["mitigations"]
        or comb_sum != totals["combinations"]
    ):
        raise ValueError(
            f"subdomains.csv sums ({risk_sum}, {mitigation_sum}, {comb_sum}) do not match "
            f"expected_totals ({totals['risks']}, {totals['mitigations']}, {totals['combinations']})"
        )
    return parsed


def _validate_sources(rows, totals):
    if len(rows) != totals["sources"]:
        raise ValueError(
            f"sources.csv: expected {totals['sources']} rows, got {len(rows)}"
        )
    for index, row in enumerate(rows, 2):
        if row["status"] not in SOURCE_STATUSES:
            raise ValueError(f"sources.csv:{index}: invalid status {row['status']!r}")
        if not row["mitigation_ref"] or not row["risk_ref"]:
            raise ValueError(f"sources.csv:{index}: missing source reference")


def load_studies(directory: Path, rr):
    if not directory.is_dir():
        return []
    studies = []
    slugs = set()
    for source in sorted(directory.glob("*/study.md")):
        folder = source.parent
        try:
            copy = SiteCopy(source.read_text(encoding="utf-8"))
            for key in REQUIRED_KEYS:
                copy.text(key)
            slug = copy.text("slug")
            if slug != folder.name or slug in slugs:
                raise ValueError(f"Mismatched or duplicate study slug {slug!r}")
            slugs.add(slug)
            license_url = copy.text("license_url")
            if not external(license_url):
                raise ValueError(f"Invalid license_url {license_url!r}")
            totals = _parse_totals(copy.text("expected_totals"))
            required_records = copy.text("required_records").split()
            if not required_records:
                raise ValueError("required_records must list at least one risk ID")
            for uid in required_records:
                if not FULL_RR_ID.fullmatch(uid):
                    raise ValueError(f"Invalid required_records ID {uid!r}")
            source_links = _parse_source_links(copy.text("source_links"))
            screening_rows = _parse_screening_rows(copy.text("screening_rows"), totals)
            correspondence_rows = _parse_correspondence_rows(
                copy.text("correspondence_rows")
            )
            cases = _parse_cases(copy)
            raw_adjudications = _read_csv(
                folder / "adjudications.csv", ADJUDICATION_COLUMNS
            )
            _validate_adjudications(raw_adjudications, totals)
            subdomains = _validate_subdomains(
                _read_csv(folder / "subdomains.csv", SUBDOMAIN_COLUMNS), totals
            )
            sources = _read_csv(folder / "sources.csv", SOURCE_COLUMNS)
            _validate_sources(sources, totals)
            for row in sources:
                row["basis_label"] = (
                    ", ".join(
                        {"doi": "DOI", "url": "URL", "title": "Title"}.get(field, field)
                        for field in row["basis"].split("+")
                    )
                    or "–"
                )

            # Structural validation succeeded; gate on the release's records.
            if not set(required_records).issubset(rr.records):
                continue

            referenced = set(required_records)
            for body in copy.entries.values():
                referenced.update(RR_ID.findall(body))
            for case in cases:
                referenced.update(case["record_ids"])
            for row in raw_adjudications:
                if row["risk_id"]:
                    referenced.add(row["risk_id"])
                referenced.update(RR_ID.findall(row["summary"]))
            missing = sorted(referenced - set(rr.records))
            if missing:
                raise ValueError(f"Unknown records referenced: {', '.join(missing)}")

            resolved_cases = [
                {
                    "id": case["id"],
                    "title": case["title"],
                    "body": case["body"],
                    "highlight": case["highlight"],
                    "records": [
                        {"id": uid, "name": rr.records[uid]["name"]}
                        for uid in case["record_ids"]
                    ],
                }
                for case in cases
            ]
            citations = (
                {
                    ref["label"]: ref["url"]
                    for ref in _parse_source_links(copy.text("citations"))
                }
                if "citations" in copy.entries
                else {}
            )
            adjudications = [
                {
                    **row,
                    "references": [
                        {"label": label, "url": citations.get(label)}
                        for label in row["primary_sources"].split("; ")
                    ],
                    "risk_name": rr.records[row["risk_id"]]["name"]
                    if row["risk_id"]
                    else "",
                }
                for row in raw_adjudications
            ]
            counts = {
                outcome: sum(1 for row in adjudications if row["outcome"] == outcome)
                for outcome in ("minted", "revised", "held", "closed")
            }
            studies.append(
                {
                    "slug": slug,
                    "path": f"/studies/{slug}",
                    "title": copy.text("title"),
                    "short_title": copy.text("short_title"),
                    "published": copy.text("published"),
                    "baseline_release": copy.text("baseline_release"),
                    "evaluated_release": copy.text("evaluated_release"),
                    "license_url": license_url,
                    "license_label": copy.text("license_label"),
                    "totals": totals,
                    "counts": counts,
                    "source_links": source_links,
                    "intro": copy.text("intro"),
                    "why_study": copy.text("why_study"),
                    "methodology": copy.text("methodology"),
                    "screening_intro": copy.text("screening_intro"),
                    "screening_rows": screening_rows,
                    "screening_caveat": copy.text("screening_caveat"),
                    "cases": resolved_cases,
                    "bridging": copy.text("bridging"),
                    "correspondence_rows": correspondence_rows,
                    "adjudications_intro": copy.text("adjudications_intro"),
                    "adjudications": adjudications,
                    "subdomains_intro": copy.text("subdomains_intro"),
                    "subdomains": subdomains,
                    "sources_intro": copy.text("sources_intro"),
                    "sources": sources,
                    "attribution": copy.text("attribution"),
                    "downloads": {
                        "pdf": f"studies/{slug}/{slug}.pdf",
                        "adjudications": f"studies/{slug}/adjudications.csv",
                        "subdomains": f"studies/{slug}/subdomains.csv",
                        "sources": f"studies/{slug}/sources.csv",
                    },
                }
            )
        except ValueError as error:
            raise ValueError(f"{folder.name}: {error}") from error
    return studies
