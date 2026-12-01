
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Stockport school term and holiday events from the council website.
# The landing page links to separate academic-year pages.
# Output is one row per published event, retaining the original date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC082"
AUTHORITY = "Stockport"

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


# -------------------------------------------- Helpers ---------------------------------------------

def get_soup(session, url):
    """Retrieve a page and return its parsed HTML."""

    response = session.get(url, timeout=30)
    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")


def get_academic_year(text):
    """Extract an academic year from text."""

    match = re.search(
        r"\b(20\d{2})\s*(?:to|[-/])\s*(20\d{2})\b",
        text,
        flags=re.IGNORECASE
    )

    if match:
        start_year = int(match.group(1))
        end_year = int(match.group(2))

        if end_year == start_year + 1:
            return f"{start_year}/{str(end_year)[-2:]}"

    return None



def discover_year_pages(session, landing_url):
    """Find academic-year pages and include the landing page itself."""

    soup = get_soup(session, landing_url)

    year_pages = {}

    # Check the landing page itself for an academic year.
    page_text = soup.get_text(" ", strip=True)

    landing_year = get_academic_year(
        page_text
    )

    if landing_year:
        year_pages[landing_year] = landing_url

    # Discover additional academic-year pages.
    for link in soup.find_all("a", href=True):

        href = link["href"].strip()
        link_text = link.get_text(" ", strip=True)

        full_url = urljoin(landing_url, href)
        path = urlparse(full_url).path.lower()

        if "school-term-dates" not in path:
            continue

        academic_year = (
            get_academic_year(link_text)
            or get_academic_year(path.replace("-", " "))
        )

        if academic_year is None:
            continue

        year_pages[academic_year] = full_url

    if not year_pages:
        raise ValueError(
            "No academic-year pages were found on the Stockport "
            "school term dates landing page."
        )

    return dict(sorted(year_pages.items()))


def get_term_context(heading):
    """Identify the term and calendar year from a heading."""

    match = re.search(
        r"\b(Autumn|Spring|Summer)\s+term\s+(20\d{2})\b",
        heading,
        flags=re.IGNORECASE
    )

    if not match:
        return None, None

    return match.group(1).title(), int(match.group(2))


def get_event_name(label):
    """Standardise event labels while retaining important distinctions."""

    label = re.sub(r"\s+", " ", label).strip().rstrip(":")

    mappings = {
        "term starts": "Term Starts",
        "term ends": "Term Ends",
        "half term holiday": "Half Term Holiday",
        "may day bank holiday": "May Day Bank Holiday",
        "spring bank holiday": "Spring Bank Holiday",
        "easter public holidays": "Easter Public Holidays",
    }

    return mappings.get(label.lower(), label.title())


def parse_event(text):
    """Separate the event label from its published date wording."""

    if ":" not in text:
        return None

    label, raw_date_text = text.split(":", 1)

    label = label.strip()
    raw_date_text = raw_date_text.strip()

    if not label or not raw_date_text:
        return None

    return get_event_name(label), raw_date_text


# --------------------------------------------- Scraper --------------------------------------------

def scrape_stockport():

    session = requests.Session()
    session.headers.update(HEADERS)

    landing_url = get_source_url(SOURCE_ID)

    # Discover the individual academic-year pages.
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

                term, year = get_term_context(heading)

                if term:
                    current_term = term

                continue

            if current_term is None:
                continue

            # Avoid accidentally extracting nested list content twice.
            if element.find("li"):
                continue

            text = element.get_text(" ", strip=True)

            if not text:
                continue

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
            "No Stockport term-date events were extracted. "
            "Check the academic-year page structure."
        )

    return pd.DataFrame(events, columns=OUTPUT_COLUMNS)
