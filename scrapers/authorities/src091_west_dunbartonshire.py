
# -------------------------------------------- Overview --------------------------------------------

# Retrieve West Dunbartonshire school term and holiday events.
# The landing page links to separate academic-year pages.
# Each year page contains term headings followed by event bullet points.
# Output is one row per event, retaining the published date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC091"
AUTHORITY = "West Dunbartonshire"

OUTPUT_COLUMNS = [
    "SOURCE_ID",
    "ACADEMIC_YEAR",
    "AUTHORITY",
    "EVENT_NAME",
    "RAW_DATE_TEXT",
    "DATE_SCRAPED",
]

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

MONTH_PATTERN = (
    r"January|February|March|April|May|June|July|August|"
    r"September|October|November|December"
)

DATE_PATTERN = re.compile(
    rf"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)?"
    rf"\s*\d{{1,2}}\s+(?:{MONTH_PATTERN})\s+\d{{4}}\b",
    flags=re.IGNORECASE
)


# -------------------------------------------- Helpers ---------------------------------------------

def get_soup(session, url):
    """Retrieve a page and return its parsed HTML."""

    response = session.get(url, timeout=30)
    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


def get_academic_year(text):
    """Extract an academic year from text or a compact URL."""

    text = text.replace("-", " ").replace("_", " ")

    match = re.search(
        r"\b(20\d{2})\s*[/ ]\s*(\d{2}|20\d{2})\b",
        text
    )

    if match:
        start_year = int(match.group(1))
        end_text = match.group(2)

        if len(end_text) == 2:
            end_year = int(str(start_year)[:2] + end_text)
        else:
            end_year = int(end_text)

        if end_year == start_year + 1:
            return f"{start_year}/{str(end_year)[-2:]}"

    # Handle URLs such as term-date-202627.
    match = re.search(r"\b(20\d{2})(\d{2})\b", text)

    if match:
        start_year = int(match.group(1))
        end_year = int(str(start_year)[:2] + match.group(2))

        if end_year == start_year + 1:
            return f"{start_year}/{str(end_year)[-2:]}"

    return None


def discover_year_pages(session, landing_url):
    """Discover academic-year pages linked from the landing page."""

    soup = get_soup(session, landing_url)

    year_pages = {}

    for link in soup.find_all("a", href=True):

        link_text = link.get_text(" ", strip=True)
        full_url = urljoin(landing_url, link["href"])

        path = urlparse(full_url).path.lower()

        # Only follow links belonging to the term-dates section.
        if "term-dates" not in path:
            continue

        academic_year = (
            get_academic_year(link_text)
            or get_academic_year(path)
        )

        if academic_year is None:
            continue

        # Avoid treating the landing page as an academic-year page.
        if full_url.rstrip("/") == landing_url.rstrip("/"):
            continue

        year_pages[academic_year] = full_url

    if not year_pages:
        raise ValueError(
            "No academic-year pages were discovered from the "
            "West Dunbartonshire term-dates landing page."
        )

    return dict(sorted(year_pages.items()))


def get_term_context(heading):
    """Identify the term from an academic-year page heading."""

    match = re.search(
        r"\b(Autumn|Spring|Summer)\s+Term\b",
        heading,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).title()

    return None


def parse_event(text):
    """Separate an event label from its published date wording."""

    text = re.sub(r"\s+", " ", text).strip()

    if not text or not DATE_PATTERN.search(text):
        return None

    if ":" in text:
        label, raw_date_text = text.split(":", 1)

        event_name = label.strip().rstrip(" -")
        raw_date_text = raw_date_text.strip()

    else:
        # Handle entries such as:
        # Schools close at 2.30 p.m. on Friday 18 December 2026
        # Schools re-open Tuesday 5 January 2027

        match = re.match(
            r"^(Schools close|Schools re-open|Schools return)\s+(.*)$",
            text,
            flags=re.IGNORECASE
        )

        if match:
            event_name = match.group(1).strip().title()
            raw_date_text = match.group(2).strip()
        else:
            # Retain the full published wording if no label separator exists.
            event_name = "School Calendar Event"
            raw_date_text = text

    if not raw_date_text:
        return None

    return event_name, raw_date_text


# --------------------------------------------- Scraper --------------------------------------------

def scrape_west_dunbartonshire():

    session = requests.Session()
    session.headers.update(HEADERS)

    landing_url = get_source_url(SOURCE_ID)

    # Discover individual academic-year pages.
    year_pages = discover_year_pages(session, landing_url)

    events = []

    for academic_year, page_url in year_pages.items():

        soup = get_soup(session, page_url)

        content = (
            soup.find("main")
            or soup.find("article")
            or soup.body
            or soup
        )

        current_term = None

        # Process headings and list items in their original page order.
        for element in content.find_all(
            ["h1", "h2", "h3", "h4", "li"]
        ):

            if element.name in ["h1", "h2", "h3", "h4"]:

                heading = element.get_text(" ", strip=True)

                term = get_term_context(heading)

                if term:
                    current_term = term

                continue

            if current_term is None:
                continue

            # Avoid extracting nested list items more than once.
            if element.find("li"):
                continue

            text = element.get_text(" ", strip=True)

            parsed = parse_event(text)

            if parsed is None:
                continue

            event_name, raw_date_text = parsed

            events.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": academic_year,
                "AUTHORITY": AUTHORITY,
                "EVENT_NAME": event_name,
                "RAW_DATE_TEXT": raw_date_text,
                "DATE_SCRAPED": date.today(),
            })

    if not events:
        raise ValueError(
            "No West Dunbartonshire term-date events were extracted. "
            "Check the academic-year pages and their HTML structure."
        )

    return pd.DataFrame(events, columns=OUTPUT_COLUMNS)
