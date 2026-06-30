from __future__ import annotations

import csv
import time
import urllib.parse
import urllib.robotparser
from dataclasses import dataclass
from typing import Iterable

import requests
from bs4 import BeautifulSoup

from config import (
    ACCEPTED_LICENSE_TOKENS,
    BLOCKED_DOMAINS,
    CURATED_SOURCES_CSV,
    IDENTIFIABLE_TERMS,
    REQUEST_DELAY_SECONDS,
    REQUEST_TIMEOUT,
    USER_AGENT,
)


@dataclass(frozen=True)
class ImageCandidate:
    image_url: str
    page_url: str
    title: str
    license: str
    author: str
    source_name: str
    context_text: str = ""


class Source:
    name = "source"

    def search(self, keywords: list[str], limit: int) -> Iterable[ImageCandidate]:
        raise NotImplementedError


def build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def allowed_by_license(license_text: str) -> bool:
    value = license_text.lower()
    return any(token in value for token in ACCEPTED_LICENSE_TOKENS)


def blocked_by_domain(url: str) -> bool:
    domain = urllib.parse.urlparse(url).netloc.lower()
    return any(blocked in domain for blocked in BLOCKED_DOMAINS)


def context_has_identifiable_terms(*values: str) -> bool:
    text = " ".join(values).lower()
    return any(term in text for term in IDENTIFIABLE_TERMS)


def robots_allowed(session: requests.Session, url: str) -> bool:
    parsed = urllib.parse.urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    parser = urllib.robotparser.RobotFileParser()
    try:
        response = session.get(robots_url, timeout=REQUEST_TIMEOUT)
        if response.status_code >= 400:
            return True
        parser.parse(response.text.splitlines())
        return parser.can_fetch(USER_AGENT, url)
    except requests.RequestException:
        return False


class WikimediaCommonsSource(Source):
    name = "wikimedia_commons"
    api_url = "https://commons.wikimedia.org/w/api.php"

    def __init__(self) -> None:
        self.session = build_session()

    def search(self, keywords: list[str], limit: int) -> Iterable[ImageCandidate]:
        seen: set[str] = set()
        for keyword in keywords:
            params = {
                "action": "query",
                "generator": "search",
                "gsrsearch": f'filetype:bitmap "{keyword}"',
                "gsrnamespace": "6",
                "gsrlimit": min(limit, 20),
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "format": "json",
            }
            try:
                response = self.session.get(
                    self.api_url, params=params, timeout=REQUEST_TIMEOUT
                )
                response.raise_for_status()
            except requests.RequestException:
                continue
            pages = response.json().get("query", {}).get("pages", {})
            for page in pages.values():
                title = page.get("title", "")
                infos = page.get("imageinfo", [])
                if not infos:
                    continue
                info = infos[0]
                metadata = info.get("extmetadata", {})
                image_url = info.get("url", "")
                page_url = info.get("descriptionurl", "")
                license_text = clean_html(
                    metadata.get("LicenseShortName", {}).get("value", "")
                    or metadata.get("UsageTerms", {}).get("value", "")
                )
                author = clean_html(metadata.get("Artist", {}).get("value", ""))
                description = clean_html(
                    metadata.get("ImageDescription", {}).get("value", "")
                )
                if image_url in seen:
                    continue
                seen.add(image_url)
                yield ImageCandidate(
                    image_url=image_url,
                    page_url=page_url,
                    title=title,
                    license=license_text,
                    author=author or "Wikimedia Commons",
                    source_name=self.name,
                    context_text=description,
                )
                time.sleep(REQUEST_DELAY_SECONDS)


class PMCOpenAccessSource(Source):
    name = "pubmed_central_open_access"
    search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

    def __init__(self) -> None:
        self.session = build_session()

    def search(self, keywords: list[str], limit: int) -> Iterable[ImageCandidate]:
        for keyword in keywords:
            ids = self._search_ids(keyword, limit)
            for pmcid in ids:
                yield from self._figures_from_article(pmcid, keyword)
                time.sleep(REQUEST_DELAY_SECONDS)

    def _search_ids(self, keyword: str, limit: int) -> list[str]:
        params = {
            "db": "pmc",
            "term": f'("{keyword}") open access[filter]',
            "retmode": "json",
            "retmax": min(limit, 20),
        }
        try:
            response = self.session.get(
                self.search_url, params=params, timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            return response.json().get("esearchresult", {}).get("idlist", [])
        except requests.RequestException:
            return []

    def _figures_from_article(
        self, pmc_numeric_id: str, keyword: str
    ) -> Iterable[ImageCandidate]:
        params = {"db": "pmc", "id": pmc_numeric_id, "retmode": "xml"}
        try:
            response = self.session.get(
                self.fetch_url, params=params, timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
        except requests.RequestException:
            return
        soup = BeautifulSoup(response.text, "xml")
        license_text = clean_html(" ".join(tag.get_text(" ") for tag in soup.find_all("license")))
        if not allowed_by_license(license_text):
            return
        pmcid_tag = soup.find("article-id", {"pub-id-type": "pmc"})
        pmcid = f"PMC{pmcid_tag.get_text(strip=True)}" if pmcid_tag else f"PMC{pmc_numeric_id}"
        page_url = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmcid}/"
        title = clean_html(soup.find("article-title").get_text(" ")) if soup.find("article-title") else page_url
        author = "PubMed Central Open Access"
        for fig in soup.find_all("fig"):
            caption = clean_html(fig.get_text(" "))
            if keyword.lower() not in caption.lower() and keyword.lower() not in title.lower():
                continue
            graphic = fig.find("graphic")
            if not graphic:
                continue
            href = graphic.get("xlink:href") or graphic.get("href")
            if not href:
                continue
            image_url = f"https://www.ncbi.nlm.nih.gov/pmc/articles/{pmcid}/bin/{href}.jpg"
            yield ImageCandidate(
                image_url=image_url,
                page_url=page_url,
                title=title,
                license=license_text[:200],
                author=author,
                source_name=self.name,
                context_text=caption,
            )


class CuratedCsvSource(Source):
    name = "curated_csv"

    def search(self, keywords: list[str], limit: int) -> Iterable[ImageCandidate]:
        if not CURATED_SOURCES_CSV.exists():
            return
        with CURATED_SOURCES_CSV.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                text = " ".join(row.values()).lower()
                if not any(keyword.lower() in text for keyword in keywords):
                    continue
                yield ImageCandidate(
                    image_url=row.get("image_url", ""),
                    page_url=row.get("page_url", ""),
                    title=row.get("title", ""),
                    license=row.get("license", ""),
                    author=row.get("author_or_institution", ""),
                    source_name=self.name,
                    context_text=row.get("notes", ""),
                )


def clean_html(value: str) -> str:
    return BeautifulSoup(value or "", "html.parser").get_text(" ", strip=True)


def default_sources() -> list[Source]:
    return [WikimediaCommonsSource(), PMCOpenAccessSource(), CuratedCsvSource()]
