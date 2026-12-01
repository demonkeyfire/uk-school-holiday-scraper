
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Wirral school term and holiday dates from the council's published page.
# The output is one row per event, retaining the published date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC096"


# -------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(heading_text):
    """
    Derive the academic year from a term heading.

    Autumn 2026 -> 2026/27
    Spring 2027 -> 2026/27
    Summer 2027 -> 2026/27
    """
    match = re.search(
        r"\b(autumn|spring|summer)\s+term\s+(\d{4})\b",
        heading_text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    term = match.group(1).lower()
    year = int(match.group(2))

    if term == "autumn":
        start_year = year
    else:
        start_year = year - 1

    return f"{start_year}/{str(start_year + 1)[-2:]}"


def normalise_text(element):
    """Extract readable text while normalising whitespace."""
    return re.sub(r"\s+", " ", element.get_text(" ", strip=True)).strip()


def contains_date_text(text):
    """
    Identify rows containing an English written date.

    The year is optional because some Wirral dates are published
    without one, with the year supplied by the term heading.
    """
    return bool(
        re.search(
            r"\b(?:"
            r"Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday"
            r")\s+)?\d{1,2}\s+"
            r"(?:January|February|March|April|May|June|July|August|"
            r"September|October|November|December)\b",
            text,
            flags=re.IGNORECASE
        )
    )


def extract_event(text):
    """
    Split a published event row into its event name and raw date text.
    """
    if "|" not in text:
        return None

    event_name, raw_date_text = text.split("|", 1)

    event_name = event_name.strip()
    raw_date_text = raw_date_text.strip()

    if not event_name or not raw_date_text:
        return None

    if not contains_date_text(raw_date_text):
        return None

    return event_name, raw_date_text


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_wirral():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers={
            "User-Agent": "SchoolHolidayResearch/1.0"
        },
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Restrict extraction to the main page content where possible.
    content = soup.find("main") or soup.find("article") or soup

    records = []
    academic_year = None

    # Process headings and likely event elements in their original page order.
    elements = content.find_all(
        ["h2", "h3", "h4", "p", "li", "tr"]
    )

    for element in elements:

        # Update the academic-year context when a term heading is encountered.
        if element.name in ["h2", "h3", "h4"]:
            heading_text = normalise_text(element)

            detected_year = get_academic_year(heading_text)

            if detected_year:
                academic_year = detected_year

            continue

        # Avoid extracting both a list item and its nested paragraph.
        if element.name == "li" and element.find("p"):
            continue

        # Avoid extracting table rows that contain nested paragraphs.
        if element.name == "tr" and element.find("p"):
            continue

        if academic_year is None:
            continue

        text = normalise_text(element)

        event = extract_event(text)

        if event is None:
            continue

        event_name, raw_date_text = event

        records.append({
            "SOURCE_ID": SOURCE_ID,
            "ACADEMIC_YEAR": academic_year,
            "AUTHORITY": "Wirral",
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": raw_date_text,
            "DATE_SCRAPED": date.today()
        })

    columns = [
        "SOURCE_ID",
        "ACADEMIC_YEAR",
        "AUTHORITY",
        "EVENT_NAME",
        "RAW_DATE_TEXT",
        "DATE_SCRAPED"
    ]

    return pd.DataFrame(records, columns=columns)
