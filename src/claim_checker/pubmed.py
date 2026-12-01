import threading
import time
import xml.etree.ElementTree as ET

import httpx

from claim_checker.models import Record, Settings

BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
PARAMS = {"tool": "burden-of-proof", "email": "jeffreyavansanten@gmail.com"}
MIN_INTERVAL = 0.34  # NCBI allows 3 requests/second without an API key


_lock = threading.Lock()


def _get(client: httpx.Client, path: str, **params) -> httpx.Response:
    # One request at a time per process, spaced out, with backoff on 429: parallel checks
    # otherwise trip NCBI's limit and the Searcher sees zero records.
    for attempt in range(4):
        with _lock:
            time.sleep(MIN_INTERVAL)
            resp = client.get(f"{BASE}/{path}", params={**PARAMS, **params}, timeout=30)
        if resp.status_code != 429:
            resp.raise_for_status()
            return resp
        time.sleep(1.5 * (attempt + 1))
    resp.raise_for_status()
    return resp


def parse_records(xml_text: str) -> list[Record]:
    root = ET.fromstring(xml_text)
    records = []
    for art in root.findall("PubmedArticle"):
        pmid = art.findtext("MedlineCitation/PMID", default="")
        title = (
            "".join(art.find("MedlineCitation/Article/ArticleTitle").itertext())
            if art.find("MedlineCitation/Article/ArticleTitle") is not None
            else ""
        )
        abstract = " ".join(
            "".join(t.itertext())
            for t in art.findall("MedlineCitation/Article/Abstract/AbstractText")
        )
        year = art.findtext(
            "MedlineCitation/Article/Journal/JournalIssue/PubDate/Year", default=""
        )
        pub_types = [
            (pt.text or "")
            for pt in art.findall(
                "MedlineCitation/Article/PublicationTypeList/PublicationType"
            )
        ]
        records.append(
            Record(
                pmid=pmid,
                title=title,
                year=year,
                abstract=abstract,
                pub_types=pub_types,
            )
        )
    return records


def build_query(query: str, settings: Settings | None) -> str:
    """Append the user's source filters. Code adds them so the model can't drop them."""
    if settings is None or not (settings.humans_only or settings.since_year):
        return query
    out = f"({query})"
    if settings.humans_only:
        out += " AND humans[MeSH Terms]"
    if settings.since_year:
        out += f' AND ("{settings.since_year}"[dp] : "3000"[dp])'
    return out


def search_pubmed(query: str, max_records: int = 30) -> list[Record]:
    """Search PubMed with `query` and return up to `max_records` records."""
    with httpx.Client() as client:
        ids = _get(
            client,
            "esearch.fcgi",
            db="pubmed",
            term=query,
            retmax=max_records,
            sort="relevance",
            retmode="json",
        ).json()["esearchresult"]["idlist"]
        if not ids:
            return []
        xml_text = _get(
            client, "efetch.fcgi", db="pubmed", id=",".join(ids), retmode="xml"
        ).text
    return parse_records(xml_text)
