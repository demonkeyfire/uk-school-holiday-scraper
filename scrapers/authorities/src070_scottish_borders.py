
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Scottish Borders school term dates, holidays, in-service days,
# school closure dates and cluster-specific casual holidays.
#
# The source contains separate pages for each academic year, connected
# through previous/next navigation. The scraper discovers these pages
# automatically and extracts date-bearing list items and paragraphs.
#
# Output is one row per published event, retaining the original date text.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC070"
AUTHORITY = "Scottish Borders"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30

MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December"
)

DATE_PATTERN = re.compile(
    rf"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)?"
    rf"\s*\d{{1,2}}(?:st|nd|rd|th)?"
    rf"\s+(?:{MONTHS})\b",
    flags=re.IGNORECASE
)


# --------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(text):
    """
    Extract an academic year from text.

    Supports formats such as:
    2026-27
    2026/27
    2026 to 2027
    """
    match = re.search(
        r"\b(20\d{2})\s*(?:-|/|to)\s*(20\d{2}|\d{2})\b",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_text = match.group(2)

    if len(end_text) == 2:
        end_year = (start_year // 100) * 100 + int(end_text)
    else:
        end_year = int(end_text)

    if end_year != start_year + 1:
        return None

    return f"{start_year}/{str(end_year)[-2:]}"


def get_year_pages(session, start_url):
    """
    Discover academic-year pages through the page's navigation links.
    """
    response = session.get(
        start_url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    year_pages = {}

    # Include the supplied page.
    page_year = get_academic_year(
        soup.get_text(" ", strip=True)
    )

    if page_year:
        year_pages[page_year] = response.url

    # Discover previous/next academic-year pages.
    for link in soup.find_all("a", href=True):

        href = link["href"]
        link_text = link.get_text(" ", strip=True)

        if "term-holiday-closure-dates" not in href.lower():
            continue

        academic_year = get_academic_year(link_text)

        if not academic_year:
            continue

        year_pages[academic_year] = urljoin(response.url, href)

    return year_pages


def identify_date(text):
    """
    Return True if the text contains a recognisable English date.
    """
    return bool(DATE_PATTERN.search(text))


def extract_event(text, section, cluster=None):
    """
    Convert a date-bearing source item into an event name and raw date text.

    Where the source uses a hyphen to separate the date and description,
    the description becomes the event name.
    """
    text = re.sub(r"\s+", " ", text).strip()

    if not identify_date(text):
        return None

    # Separate date and description using the source's hyphen separator.
    parts = re.split(r"\s+-\s+", text, maxsplit=1)

    if len(parts) == 2 and identify_date(parts[0]):
        raw_date_text = parts[0].strip()
        event_name = parts[1].strip()

    else:
        # Some entries contain a descriptive prefix before the date,
        # for example "Common Riding Friday 11 June 2027".
        date_match = DATE_PATTERN.search(text)

        if date_match:
            prefix = text[:date_match.start()].strip()
            raw_date_text = text[date_match.start():].strip()

            if prefix:
                event_name = prefix
            elif cluster:
                event_name = f"Casual Holiday - {cluster}"
            else:
                event_name = section

        else:
            return None

    event_name = event_name.rstrip(" .")

    if cluster and event_name == section:
        event_name = f"Casual Holiday - {cluster}"

    return {
        "EVENT_NAME": event_name,
        "RAW_DATE_TEXT": raw_date_text
    }


def scrape_year_page(session, page_url, academic_year):
    """
    Extract events from one academic-year page.
    """
    response = session.get(
        page_url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Prefer the main content area to avoid extracting footer navigation.
    content = soup.find("main") or soup.find("article") or soup

    records = []
    current_section = None
    current_cluster = None
    date_scraped = date.today()

    # Process headings and content in their published document order.
    for element in content.find_all(
        ["h1", "h2", "h3", "h4", "h5", "li", "p"]
    ):

        text = element.get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", text).strip()

        if not text:
            continue

        # Ignore paragraphs nested inside list items to avoid duplicates.
        if element.name == "p" and element.find_parent("li"):
            continue

        if element.name in ["h1", "h2", "h3", "h4", "h5"]:

            # Ignore the page title and academic-year heading.
            if get_academic_year(text):
                current_cluster = None
                continue

            # Casual holiday headings identify individual clusters.
            if text.lower() == "casual holidays":
                current_section = "Casual Holiday"
                current_cluster = None
                continue

            if current_section == "Casual Holiday":
                current_cluster = text
                continue

            current_section = text
            current_cluster = None
            continue

        # Only extract individual list items and standalone date paragraphs.
        if element.name == "li":
            if element.find_parent("li"):
                continue

        if not identify_date(text):
            continue

        if not current_section:
            continue

        event = extract_event(
            text,
            current_section,
            current_cluster
        )

        if event is None:
            continue

        records.append({
            "SOURCE_ID": SOURCE_ID,
            "ACADEMIC_YEAR": academic_year,
            "AUTHORITY": AUTHORITY,
            "EVENT_NAME": event["EVENT_NAME"],
            "RAW_DATE_TEXT": event["RAW_DATE_TEXT"],
            "DATE_SCRAPED": date_scraped
        })

    return records


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_scottish_borders():

    start_url = get_source_url(SOURCE_ID)

    session = requests.Session()

    year_pages = get_year_pages(
        session,
        start_url
    )

    if not year_pages:
        raise ValueError(
            "No academic-year pages were discovered. "
            "Check the page headings and navigation links."
        )

    records = []

    for academic_year, page_url in sorted(year_pages.items()):

        year_records = scrape_year_page(
            session,
            page_url,
            academic_year
        )

        records.extend(year_records)

    if not records:
        raise ValueError(
            "No school date records were extracted. "
            "Check the page headings and date-bearing content."
        )

    results = pd.DataFrame(
        records,
        columns=[
            "SOURCE_ID",
            "ACADEMIC_YEAR",
            "AUTHORITY",
            "EVENT_NAME",
            "RAW_DATE_TEXT",
            "DATE_SCRAPED"
        ]
    )

    results = results.drop_duplicates(
        subset=[
            "SOURCE_ID",
            "ACADEMIC_YEAR",
            "EVENT_NAME",
            "RAW_DATE_TEXT"
        ]
    ).reset_index(drop=True)

    return results
