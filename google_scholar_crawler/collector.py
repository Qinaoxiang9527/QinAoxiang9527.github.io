"""Read public Scholar profile pages; fail closed on blocks or markup changes."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup


def count(text):
    value = text.strip().replace(",", "")
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("Missing or invalid citation count")
    return int(value)


def parse_page(html, profile_id):
    soup = BeautifulSoup(html, "html.parser")
    total = soup.select_one("#gsc_rsb_st .gsc_rsb_std")
    more = soup.select_one("#gsc_bpf_more")
    if not soup.select_one("#gsc_prf_in") or total is None or more is None:
        raise ValueError("Not a complete public Scholar profile (blocked or changed markup)")
    papers = {}
    for row in soup.select(".gsc_a_tr"):
        title = row.select_one(".gsc_a_at")
        citations = row.select_one(".gsc_a_ac")
        if title is None or citations is None:
            raise ValueError("Incomplete publication row")
        paper_id = parse_qs(urlparse(title.get("href", "")).query).get(
            "citation_for_view", [""])[0]
        if not paper_id.startswith(profile_id + ":") or paper_id in papers:
            raise ValueError("Wrong profile or duplicate publication ID")
        title_text = title.get_text(" ", strip=True)
        if not title_text:
            raise ValueError("Missing publication title")
        # Scholar renders an empty citation link for an indexed, uncited paper.
        citation_text = citations.get_text(strip=True)
        papers[paper_id] = {"title": title_text,
                            "num_citations": count(citation_text) if citation_text else 0}
    if not papers:
        raise ValueError("No publication rows; refusing to overwrite the last good snapshot")
    return count(total.get_text()), papers, not more.has_attr("disabled")


def fetch_page(url):
    request = Request(url, headers={
        "User-Agent": "academic-homepage-citation-updater/1.0",
        "Accept-Language": "en-US,en;q=0.9",
    })
    # No login, proxy rotation, CAPTCHA handling or unbounded retries.
    with urlopen(request, timeout=25) as response:
        return response.read()


def collect(profile_id, fetch=fetch_page):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", profile_id):
        raise ValueError("Invalid Scholar profile ID")
    publications = {}
    total = None
    for start in range(0, 2000, 100):
        url = "https://scholar.google.com/citations?" + urlencode({
            "user": profile_id, "hl": "en", "pagesize": 100, "cstart": start,
        })
        page_total, papers, more = parse_page(fetch(url), profile_id)
        if total is not None and page_total != total:
            raise ValueError("Profile changed during pagination; retry on the next run")
        if publications.keys() & papers.keys():
            raise ValueError("Repeated publication page; refusing a partial snapshot")
        total = page_total
        publications.update(papers)
        if not more:
            return {
                "schema_version": 1, "scholar_id": profile_id,
                "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "citedby": total, "publications": publications,
            }
    raise ValueError("Pagination limit exceeded; refusing a partial snapshot")


def refresh(profile_id, output, fetch=fetch_page):
    snapshot = collect(profile_id, fetch)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output)
    return snapshot
