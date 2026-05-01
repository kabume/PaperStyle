#!/usr/bin/env python3
"""Fetch published papers with arXiv source packages from configurable journals.

The query is driven by a JSON config so that the paper count, journal set, and
topic filter can change over time. One invariant is always enforced here:
returned papers must have an arXiv source package that is downloadable from the
``/e-print`` endpoint.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterable, Pattern

import requests

from target_layout import discovery_results_json_path, discovery_results_text_path


OPENALEX_BASE_URL = "https://api.openalex.org/works"
ARXIV_API_URL = "https://export.arxiv.org/api/query"
ARXIV_EPRINT_URL = "https://arxiv.org/e-print/{arxiv_id}"
OPENALEX_ARXIV_SOURCE_IDS = (
    "https://openalex.org/S4306400194",
    "https://openalex.org/S4393918464",
)

ATOM_NS = {"atom": "http://www.w3.org/2005/Atom"}
ARXIV_NS = "http://arxiv.org/schemas/atom"


@dataclass(frozen=True)
class JournalSpec:
    name: str
    openalex_source_id: str


@dataclass(frozen=True)
class TopicFilterRules:
    enabled: bool
    journal_scope_accept: frozenset[str]
    rejected_title_prefixes: tuple[str, ...]
    title_patterns: tuple[tuple[str, Pattern[str]], ...]
    allowed_arxiv_categories_for_borderline: frozenset[str]
    high_confidence_labels: frozenset[str]


@dataclass(frozen=True)
class Candidate:
    title: str
    journal: str
    journal_source_id: str
    publication_date: str
    doi: str | None
    openalex_id: str
    arxiv_id: str
    topic_label: str
    topic_reason: str


@dataclass(frozen=True)
class ArxivRecord:
    arxiv_id: str
    versioned_id: str
    title: str
    published: str
    updated: str
    doi: str | None
    categories: tuple[str, ...]


@dataclass(frozen=True)
class SelectedPaper:
    rank: int
    candidate: Candidate
    record: ArxivRecord
    source_mime_type: str
    title_match_score: float


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def canonical_query_config_path(root: Path | None = None) -> Path:
    base = root or project_root()
    return base / "configs" / "corpus_queries" / "nature_family_optics.json"


def relative_to_project(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(project_root()))
    except ValueError:
        return str(resolved)


def build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "PaperStyle configurable paper fetcher/1.0",
            "Accept": "application/json, application/atom+xml, text/xml;q=0.9, */*;q=0.8",
        }
    )
    return session


def parse_args() -> argparse.Namespace:
    root = project_root()
    parser = argparse.ArgumentParser(
        description="Fetch configurable published papers that have downloadable arXiv source packages."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=canonical_query_config_path(root),
        help="Path to the JSON query config.",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=None,
        help="Optional CLI override for the number of returned papers.",
    )
    parser.add_argument(
        "--from-date",
        default=None,
        help="Optional CLI override for publication.from_date (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--request-delay",
        type=float,
        default=0.25,
        help="Delay in seconds between outbound requests.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=discovery_results_json_path(),
        help="Path to the structured JSON output.",
    )
    parser.add_argument(
        "--output-text",
        type=Path,
        default=discovery_results_text_path(),
        help="Path to the human-readable text output.",
    )
    return parser.parse_args()


def load_config(path: Path) -> dict[str, Any]:
    config = json.loads(path.resolve().read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("Config root must be a JSON object.")
    if not config.get("constraints", {}).get("require_arxiv_source", False):
        raise ValueError(
            "Config must set constraints.require_arxiv_source=true. "
            "This project always enforces arXiv source availability."
        )
    if "journals" not in config or not config["journals"]:
        raise ValueError("Config must define a non-empty journals list.")
    return config


def apply_cli_overrides(config: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    merged = copy.deepcopy(config)
    if args.top_n is not None:
        merged["top_n"] = args.top_n
    if args.from_date is not None:
        merged.setdefault("publication", {})["from_date"] = args.from_date
    return merged


def build_journal_specs(config: dict[str, Any]) -> list[JournalSpec]:
    journals: list[JournalSpec] = []
    for item in config["journals"]:
        journals.append(
            JournalSpec(
                name=item["name"],
                openalex_source_id=item["openalex_source_id"],
            )
        )
    return journals


def build_topic_rules(config: dict[str, Any]) -> TopicFilterRules:
    topic_filter = config.get("topic_filter", {})
    enabled = bool(topic_filter.get("enabled", False))
    patterns: list[tuple[str, Pattern[str]]] = []
    for item in topic_filter.get("title_patterns", []):
        patterns.append((item["label"], re.compile(item["pattern"], re.IGNORECASE)))

    return TopicFilterRules(
        enabled=enabled,
        journal_scope_accept=frozenset(topic_filter.get("accept_journals_by_scope", [])),
        rejected_title_prefixes=tuple(
            prefix.casefold() for prefix in topic_filter.get("rejected_title_prefixes", [])
        ),
        title_patterns=tuple(patterns),
        allowed_arxiv_categories_for_borderline=frozenset(
            topic_filter.get("allowed_arxiv_categories_for_borderline", [])
        ),
        high_confidence_labels=frozenset(topic_filter.get("high_confidence_labels", [])),
    )


def normalize_arxiv_id(value: str) -> str:
    return re.sub(r"v\d+$", "", value.strip())


def normalize_title(value: str) -> str:
    lowered = value.casefold()
    alnum_only = re.sub(r"[^a-z0-9]+", " ", lowered)
    return re.sub(r"\s+", " ", alnum_only).strip()


def title_similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, normalize_title(left), normalize_title(right)).ratio()


def is_rejected_title(title: str, topic_rules: TopicFilterRules) -> bool:
    lowered = title.casefold().strip()
    return any(lowered.startswith(prefix) for prefix in topic_rules.rejected_title_prefixes)


def classify_topic(title: str, journal: str, topic_rules: TopicFilterRules) -> tuple[str, str] | None:
    if not topic_rules.enabled:
        return ("disabled", "topic-filter disabled")
    if is_rejected_title(title, topic_rules):
        return None
    if journal in topic_rules.journal_scope_accept:
        return ("journal-scope", f"journal-scope: {journal}")
    for label, pattern in topic_rules.title_patterns:
        if pattern.search(title):
            return (label, f"title-match: {label}")
    return None


def extract_arxiv_ids(locations: list[dict[str, Any]]) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    patterns = (
        re.compile(r"arxiv\.org/(?:abs|pdf)/([^/?#]+)", re.IGNORECASE),
        re.compile(r"pmh:oai:arXiv\.org:([^/?#]+)", re.IGNORECASE),
        re.compile(r"10\.48550/arxiv\.([^/?#]+)", re.IGNORECASE),
    )
    for location in locations or []:
        for candidate in (
            location.get("landing_page_url"),
            location.get("pdf_url"),
            location.get("id"),
        ):
            if not candidate:
                continue
            for pattern in patterns:
                match = pattern.search(candidate)
                if match:
                    arxiv_id = normalize_arxiv_id(match.group(1))
                    if arxiv_id not in seen:
                        found.append(arxiv_id)
                        seen.add(arxiv_id)
                    break
    return found


def fetch_openalex_candidates(
    session: requests.Session,
    journals: list[JournalSpec],
    from_date: str,
    request_delay: float,
    topic_rules: TopicFilterRules,
) -> list[Candidate]:
    candidates: list[Candidate] = []
    arxiv_filter = "|".join(OPENALEX_ARXIV_SOURCE_IDS)
    select_fields = "id,title,publication_date,doi,locations"

    for journal in journals:
        page = 1
        while True:
            params = {
                "filter": (
                    f"primary_location.source.id:{journal.openalex_source_id},"
                    f"locations.source.id:{arxiv_filter},"
                    f"from_publication_date:{from_date}"
                ),
                "sort": "publication_date:desc",
                "per-page": 200,
                "page": page,
                "select": select_fields,
            }
            response = session.get(OPENALEX_BASE_URL, params=params, timeout=60)
            response.raise_for_status()
            payload = response.json()
            results = payload["results"]
            if not results:
                break

            for item in results:
                title = (item.get("title") or "").strip()
                topic = classify_topic(title, journal.name, topic_rules)
                if topic is None:
                    continue
                arxiv_ids = extract_arxiv_ids(item.get("locations") or [])
                if not arxiv_ids:
                    continue
                topic_label, topic_reason = topic
                candidates.append(
                    Candidate(
                        title=title,
                        journal=journal.name,
                        journal_source_id=journal.openalex_source_id,
                        publication_date=item.get("publication_date") or "",
                        doi=item.get("doi"),
                        openalex_id=item.get("id") or "",
                        arxiv_id=arxiv_ids[0],
                        topic_label=topic_label,
                        topic_reason=topic_reason,
                    )
                )

            if page * 200 >= payload["meta"]["count"]:
                break

            page += 1
            time.sleep(request_delay)

    unique: dict[tuple[str, str], Candidate] = {}
    for candidate in candidates:
        key = (candidate.journal, candidate.arxiv_id)
        unique.setdefault(key, candidate)
    return list(unique.values())


def chunked(values: Iterable[str], size: int) -> Iterable[list[str]]:
    batch: list[str] = []
    for value in values:
        batch.append(value)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


def fetch_arxiv_records(
    session: requests.Session, arxiv_ids: list[str], request_delay: float
) -> dict[str, ArxivRecord]:
    records: dict[str, ArxivRecord] = {}
    for batch in chunked(arxiv_ids, 50):
        response = session.get(
            ARXIV_API_URL,
            params={"id_list": ",".join(batch), "max_results": len(batch)},
            timeout=60,
        )
        response.raise_for_status()
        root = ET.fromstring(response.text)
        for entry in root.findall("atom:entry", ATOM_NS):
            raw_id = entry.findtext("atom:id", default="", namespaces=ATOM_NS)
            match = re.search(r"/abs/([^/?#]+)", raw_id)
            if not match:
                continue
            versioned_id = match.group(1)
            arxiv_id = normalize_arxiv_id(versioned_id)
            categories = tuple(
                category.attrib.get("term", "")
                for category in entry.findall("atom:category", ATOM_NS)
                if category.attrib.get("term")
            )
            records[arxiv_id] = ArxivRecord(
                arxiv_id=arxiv_id,
                versioned_id=versioned_id,
                title=(entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip(),
                published=entry.findtext("atom:published", default="", namespaces=ATOM_NS),
                updated=entry.findtext("atom:updated", default="", namespaces=ATOM_NS),
                doi=entry.findtext(f"{{{ARXIV_NS}}}doi"),
                categories=categories,
            )
        time.sleep(request_delay)
    return records


def evaluate_title_match(candidate: Candidate, record: ArxivRecord) -> tuple[bool, float]:
    if normalize_title(candidate.title) == normalize_title(record.title):
        return True, 1.0
    if normalize_title(candidate.title) in normalize_title(record.title):
        return True, 0.95
    if normalize_title(record.title) in normalize_title(candidate.title):
        return True, 0.95
    similarity = title_similarity(candidate.title, record.title)
    return similarity >= 0.58, similarity


def passes_topic_guard(
    candidate: Candidate, record: ArxivRecord, topic_rules: TopicFilterRules
) -> bool:
    if not topic_rules.enabled:
        return True
    if candidate.journal in topic_rules.journal_scope_accept:
        return True
    if candidate.topic_label in topic_rules.high_confidence_labels:
        return True
    return bool(
        topic_rules.allowed_arxiv_categories_for_borderline.intersection(record.categories)
    )


def probe_arxiv_source(
    session: requests.Session, arxiv_id: str, request_delay: float
) -> tuple[bool, str]:
    response = session.get(
        ARXIV_EPRINT_URL.format(arxiv_id=arxiv_id),
        stream=True,
        timeout=60,
    )
    content_type = (response.headers.get("content-type") or "").lower()
    content_disposition = (response.headers.get("content-disposition") or "").lower()
    response.close()
    time.sleep(request_delay)

    if response.status_code != 200:
        return False, content_type or f"http-{response.status_code}"
    if "pdf" in content_type:
        return False, content_type
    if "html" in content_type or "text/plain" in content_type:
        return False, content_type
    if any(token in content_type for token in ("gzip", "octet-stream", "x-tar", "x-eprint", "gtar")):
        return True, content_type
    if any(token in content_disposition for token in (".tar", ".tgz", ".gz", ".zip")):
        return True, content_type or content_disposition
    return False, content_type or content_disposition or "unknown"


def select_papers(
    session: requests.Session,
    candidates: list[Candidate],
    arxiv_records: dict[str, ArxivRecord],
    topic_rules: TopicFilterRules,
    top_n: int,
    request_delay: float,
) -> tuple[list[SelectedPaper], dict[str, int]]:
    enriched: list[tuple[Candidate, ArxivRecord, float]] = []
    title_match_failures = 0
    topic_guard_failures = 0

    for candidate in candidates:
        record = arxiv_records.get(candidate.arxiv_id)
        if not record:
            continue
        title_ok, similarity = evaluate_title_match(candidate, record)
        if not title_ok:
            title_match_failures += 1
            continue
        if not passes_topic_guard(candidate, record, topic_rules):
            topic_guard_failures += 1
            continue
        enriched.append((candidate, record, similarity))

    enriched.sort(key=lambda item: item[1].published, reverse=True)

    selected: list[SelectedPaper] = []
    seen_arxiv_ids: set[str] = set()
    source_probe_failures = 0

    for candidate, record, similarity in enriched:
        if record.arxiv_id in seen_arxiv_ids:
            continue
        source_ok, source_mime = probe_arxiv_source(session, record.arxiv_id, request_delay)
        if not source_ok:
            source_probe_failures += 1
            continue
        selected.append(
            SelectedPaper(
                rank=len(selected) + 1,
                candidate=candidate,
                record=record,
                source_mime_type=source_mime,
                title_match_score=similarity,
            )
        )
        seen_arxiv_ids.add(record.arxiv_id)
        print(
            f"Accepted {len(selected):02d}/{top_n}: "
            f"{record.arxiv_id} | {candidate.journal} | {candidate.title}"
        )
        if len(selected) >= top_n:
            break

    stats = {
        "candidate_count_after_openalex": len(candidates),
        "title_match_failures": title_match_failures,
        "topic_guard_failures": topic_guard_failures,
        "source_probe_failures": source_probe_failures,
        "selected_count": len(selected),
    }
    return selected, stats


def build_document(
    config: dict[str, Any],
    selected: list[SelectedPaper],
    output_text_path: Path,
    stats: dict[str, int],
) -> dict[str, Any]:
    generated_at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    papers: list[dict[str, Any]] = []
    for item in selected:
        papers.append(
            {
                "rank": item.rank,
                "title": item.candidate.title,
                "doi": item.candidate.doi,
                "journal": {
                    "name": item.candidate.journal,
                    "openalex_source_id": item.candidate.journal_source_id,
                    "publication_date": item.candidate.publication_date,
                },
                "openalex": {
                    "id": item.candidate.openalex_id,
                },
                "topic_filter": {
                    "label": item.candidate.topic_label,
                    "reason": item.candidate.topic_reason,
                },
                "arxiv": {
                    "id": item.record.arxiv_id,
                    "versioned_id": item.record.versioned_id,
                    "title": item.record.title,
                    "published": item.record.published,
                    "updated": item.record.updated,
                    "doi": item.record.doi,
                    "categories": list(item.record.categories),
                    "abstract_url": f"https://arxiv.org/abs/{item.record.arxiv_id}",
                    "source_url": f"https://arxiv.org/e-print/{item.record.arxiv_id}",
                    "source_mime_type": item.source_mime_type,
                    "source_verified": True,
                },
                "matching": {
                    "title_match_score": round(item.title_match_score, 4),
                },
            }
        )

    return {
        "metadata": {
            "generated_at_utc": generated_at,
            "query_name": config.get("query_name", "unnamed-query"),
            "top_n_requested": int(config["top_n"]),
            "top_n_returned": len(papers),
            "publication_filter": config.get("publication", {}),
            "sorting": config.get("sorting", {}),
            "constraints": config.get("constraints", {}),
            "journals": config.get("journals", []),
            "topic_filter": config.get("topic_filter", {}),
            "source_availability_rule": (
                "Only keep entries whose arXiv e-print endpoint returns a non-PDF "
                "source-like payload."
            ),
            "human_readable_report": relative_to_project(output_text_path),
            "stats": stats,
        },
        "papers": papers,
    }


def format_document_as_text(document: dict[str, Any]) -> str:
    metadata = document["metadata"]
    journals = ", ".join(item["name"] for item in metadata["journals"])
    publication_from_date = metadata.get("publication_filter", {}).get("from_date", "N/A")
    topic_enabled = metadata.get("topic_filter", {}).get("enabled", False)
    topic_summary = (
        "enabled; accepted journal scopes = "
        + ", ".join(metadata["topic_filter"].get("accept_journals_by_scope", []))
        if topic_enabled
        else "disabled"
    )

    lines = [
        "PaperStyle Results",
        f"Generated at (UTC): {metadata['generated_at_utc']}",
        f"Query name: {metadata['query_name']}",
        f"Publication filter start date: {publication_from_date}",
        f"Target journals: {journals}",
        "Sorting rule: descending by arXiv first submission date",
        f"Topic filter: {topic_summary}",
        f"LaTeX/source rule: {metadata['source_availability_rule']}",
        "",
    ]

    for paper in document["papers"]:
        lines.extend(
            [
                f"{paper['rank']}. {paper['title']}",
                f"   arXiv upload date: {paper['arxiv']['published']}",
                f"   Published journal: {paper['journal']['name']}",
                f"   Journal publication date: {paper['journal']['publication_date']}",
                f"   DOI: {paper['doi'] or 'N/A'}",
                f"   arXiv ID: {paper['arxiv']['id']}",
                f"   arXiv title: {paper['arxiv']['title']}",
                f"   arXiv abstract page: {paper['arxiv']['abstract_url']}",
                f"   arXiv LaTeX/source download: {paper['arxiv']['source_url']}",
                f"   arXiv source MIME type: {paper['arxiv']['source_mime_type']}",
                f"   arXiv categories: {', '.join(paper['arxiv']['categories']) or 'N/A'}",
                f"   Topic filter reason: {paper['topic_filter']['reason']}",
                "",
            ]
        )

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    args = parse_args()
    config = apply_cli_overrides(load_config(args.config.resolve()), args)
    journals = build_journal_specs(config)
    topic_rules = build_topic_rules(config)

    output_json_path = args.output_json.resolve()
    output_text_path = args.output_text.resolve()
    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_text_path.parent.mkdir(parents=True, exist_ok=True)

    session = build_session()
    from_date = config["publication"]["from_date"]
    top_n = int(config["top_n"])

    print("Fetching OpenAlex candidates...")
    candidates = fetch_openalex_candidates(
        session=session,
        journals=journals,
        from_date=from_date,
        request_delay=args.request_delay,
        topic_rules=topic_rules,
    )
    print(f"OpenAlex candidates with arXiv links: {len(candidates)}")
    if not candidates:
        raise SystemExit("No candidates found. Try widening the query config.")

    unique_arxiv_ids = sorted({candidate.arxiv_id for candidate in candidates})
    print(f"Fetching arXiv metadata for {len(unique_arxiv_ids)} unique IDs...")
    arxiv_records = fetch_arxiv_records(session, unique_arxiv_ids, args.request_delay)
    print(f"Retrieved arXiv records: {len(arxiv_records)}")

    selected, stats = select_papers(
        session=session,
        candidates=candidates,
        arxiv_records=arxiv_records,
        topic_rules=topic_rules,
        top_n=top_n,
        request_delay=args.request_delay,
    )
    if len(selected) < top_n:
        raise SystemExit(
            f"Only found {len(selected)} qualifying papers with arXiv source packages; "
            "consider widening the config."
        )

    document = build_document(config, selected, output_text_path, stats)
    output_json_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    output_text_path.write_text(format_document_as_text(document), encoding="utf-8")
    print(f"Wrote JSON report to {output_json_path}")
    print(f"Wrote text report to {output_text_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
