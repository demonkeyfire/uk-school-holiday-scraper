
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Sandwell school term dates and holidays.
#
# The main landing page links to separate pages for each academic year.
# Each year page contains three term headings, followed by bullet-pointed
# events. The scraper discovers the available year pages automatically.
#
# Output is one row per published event, retaining the original date wording.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC069"
AUTHORITY = "Sandwell"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(text):
    """
    Extract academic year from text or URL.

    Supports formats such as:
    2025/26
    2025-26
    2025 to 2026
    202526
    """
    match = re.search(
        r"(20\d{2})\s*(?:/|-|to)\s*(20\d{2}|\d{2})",
        text,
        flags=re.IGNORECASE
    )

    if match:
        start_year = int(match.group(1))
        end_text = match.group(2)

        end_year = (
            int(end_text)
            if len(end_text) == 4
            else (start_year // 100) * 100 + int(end_text)
        )

        if end_year == start_year + 1:
            return f"{start_year}/{str(end_year)[-2:]}"

    # Support year strings embedded in URLs, e.g. 202526.
    match = re.search(r"(20\d{2})(\d{2})(?:\D|$)", text)

    if match:
        start_year = int(match.group(1))
        end_year = (start_year // 100) * 100 + int(match.group(2))

        if end_year == start_year + 1:
            return f"{start_year}/{str(end_year)[-2:]}"

    return None


def get_year_pages(soup, landing_url):
    """
    Discover academic-year pages linked from the main landing page.
    """
    year_pages = {}

    for link in soup.find_all("a", href=True):

        link_text = link.get_text(" ", strip=True)
        href = link["href"]

        combined_text = f"{link_text} {href}"

        if "school-term-dates-holidays" not in href.lower():
            continue

        academic_year = get_academic_year(combined_text)

        if not academic_year:
            continue

        page_url = urljoin(landing_url, href)
        year_pages[academic_year] = page_url

    return year_pages


def identify_term(text):
    """
    Identify Autumn, Spring or Summer term headings.
    """
    match = re.match(
        r"^(Autumn|Spring|Summer)\s+term\b",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).title()

    return None


def parse_event(text, term):
    """
    Identify an event and retain its published date wording.
    """
    text = re.sub(r"\s+", " ", text).strip()

    patterns = [
        (r"^Term starts\s*:\s*", f"{term} Term - Term Starts"),
        (r"^Half[- ]term holiday\s*:\s*", f"{term} Term - Half Term"),
        (r"^Term ends\s*:\s*", f"{term} Term - Term Ends"),
        (r"^Christmas holiday\s*:\s*", "Christmas Holiday"),
        (r"^Easter holiday\s*:\s*", "Easter Holiday"),
        (r"^Summer holiday starts\s*:\s*", "Summer Holiday Starts"),
    ]

    for pattern, event_name in patterns:

        match = re.match(pattern, text, flags=re.IGNORECASE)

        if match:
            raw_date_text = text[match.end():].strip()

            return {
                "EVENT_NAME": event_name,
                "RAW_DATE_TEXT": raw_date_text
            }

    return None


def scrape_year_page(session, page_url, academic_year):
    """
    Extract events from an individual academic-year page.
    """
    response = session.get(
        page_url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    records = []
    current_term = None
    date_scraped = date.today()

    for heading in soup.find_all(["h2", "h3"]):

        term = identify_term(
            heading.get_text(" ", strip=True)
        )

        if not term:
            continue

        current_term = term

        # Find the list belonging to this term heading.
        next_list = heading.find_next("ul")
        next_heading = heading.find_next(["h2", "h3"])

        # Avoid accidentally using a list belonging to a later section.
        if next_list is None:
            continue

        if (
            next_heading is not None
            and next_heading.sourceline is not None
            and next_list.sourceline is not None
            and next_heading.sourceline < next_list.sourceline
        ):
            continue

        for item in next_list.find_all("li", recursive=False):

            text = item.get_text(" ", strip=True)

            event = parse_event(text, current_term)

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

def scrape_sandwell():

    landing_url = get_source_url(SOURCE_ID)

    session = requests.Session()

    response = session.get(
        landing_url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    year_pages = get_year_pages(soup, response.url)

    if not year_pages:
        raise ValueError(
            "No academic-year pages were found on the Sandwell landing page. "
            "Check the links and page structure."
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
            "No school date records were extracted from the Sandwell "
            "academic-year pages. Check the term headings and lists."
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
