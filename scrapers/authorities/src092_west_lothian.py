
# -------------------------------------------- Overview --------------------------------------------

# Retrieve West Lothian school term and holiday events.
# The landing page links to separate academic-year pages.
# Each year page contains term sections and individual calendar events.
# Output is one row per event, retaining the published date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC092"
AUTHORITY = "West Lothian"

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

MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December"
)

DATE_PATTERN = re.compile(
    rf"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)?"
    rf"\s*\d{{1,2}}\s+(?:{MONTHS})\s+\d{{4}}\b",
    flags=re.IGNORECASE
)


# -------------------------------------------- Helpers ---------------------------------------------

def get_soup(session, url):
    """Retrieve a page and return its parsed HTML."""

    response = session.get(url, timeout=30)
    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


def get_academic_year(text):
    """Extract an academic year from text or a URL."""

    text = text.replace("-", " ").replace("_", " ")

    match = re.search(
        r"\b(20\d{2})\s*(?:/|to| )\s*(\d{2}|20\d{2})\b",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_text = match.group(2)

    if len(end_text) == 2:
        end_year = int(str(start_year)[:2] + end_text)
    else:
        end_year = int(end_text)

    if end_year != start_year + 1:
        return None

    return f"{start_year}/{str(end_year)[-2:]}"


def discover_year_pages(session, landing_url):
    """Discover academic-year pages from the council landing page."""

    soup = get_soup(session, landing_url)

    year_pages = {}

    for link in soup.find_all("a", href=True):

        link_text = link.get_text(" ", strip=True)
        full_url = urljoin(landing_url, link["href"])

        path = urlparse(full_url).path.lower()

        # Only follow links within the school-holidays section.
        if "school-terms-and-holidays" not in path:
            continue

        academic_year = (
            get_academic_year(link_text)
            or get_academic_year(path)
        )

        if academic_year is None:
            continue

        if full_url.rstrip("/") == landing_url.rstrip("/"):
            continue

        year_pages[academic_year] = full_url

    if not year_pages:
        raise ValueError(
            "No academic-year pages found on the West Lothian "
            "school holidays landing page."
        )

    return dict(sorted(year_pages.items()))


def get_term_context(heading):
    """Identify the term section from its heading."""

    match = re.search(
        r"\bTerm\s*(1|2|3)\b",
        heading,
        flags=re.IGNORECASE
    )

    if match:
        return f"Term {match.group(1)}"

    return None


def clean_text(text):
    """Normalise whitespace without changing the published wording."""

    return re.sub(r"\s+", " ", text).strip()


def parse_event(text):
    """Separate an event label from its published date text."""

    text = clean_text(text)

    if not text or not DATE_PATTERN.search(text):
        return None

    # The council's published content commonly separates the event
    # description and date with a vertical bar.
    if "|" in text:
        label, raw_date_text = text.split("|", 1)

        label = clean_text(label).strip(" :-")
        raw_date_text = clean_text(raw_date_text)

        if label and raw_date_text:
            return label, raw_date_text

    # Also support colon-separated event descriptions.
    if ":" in text:
        label, raw_date_text = text.split(":", 1)

        label = clean_text(label).strip(" :-")
        raw_date_text = clean_text(raw_date_text)

        if label and raw_date_text and DATE_PATTERN.search(raw_date_text):
            return label, raw_date_text

    # If the event and date are not explicitly separated, retain
    # the complete published text rather than inventing a label.
    return "School Calendar Event", text


# --------------------------------------------- Scraper --------------------------------------------

def scrape_west_lothian():

    session = requests.Session()
    session.headers.update(HEADERS)

    landing_url = get_source_url(SOURCE_ID)

    # Discover the academic-year pages.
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

        # Process headings and likely event elements in page order.
        for element in content.find_all(
            ["h1", "h2", "h3", "h4", "p", "li", "td"]
        ):

            if element.name in ["h1", "h2", "h3", "h4"]:

                heading = element.get_text(" ", strip=True)

                term = get_term_context(heading)

                if term:
                    current_term = term

                continue

            if current_term is None:
                continue

            # Avoid extracting parent elements containing nested events.
            if element.find(["p", "li", "td"]):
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
            "No West Lothian school calendar events were extracted. "
            "Check the year-page links and event HTML structure."
        )

    return pd.DataFrame(events, columns=OUTPUT_COLUMNS)
