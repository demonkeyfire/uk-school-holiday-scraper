
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Northern Ireland school holiday and term-date rows from the
# Department of Education website.
#
# The page is organised by academic year, with a table of events beneath
# each academic-year heading. The scraper retains the original date wording.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC058"
AUTHORITY = "Northern Ireland"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """
    Convert a heading such as 'School holidays 2026 / 2027'
    into the format 2026/27.
    """
    match = re.search(
        r"School holidays\s+(\d{4})\s*/\s*(\d{4})",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_year = int(match.group(2))

    if end_year != start_year + 1:
        return None

    return f"{start_year}/{str(end_year)[-2:]}"


def get_year_table(heading):
    """
    Find the first table following an academic-year heading,
    stopping if another heading is encountered first.
    """
    for element in heading.find_all_next(["h2", "h3", "h4", "table"]):

        if element.name == "table":
            return element

        # A new heading means the current section has no table.
        if normalise_academic_year(element.get_text(" ", strip=True)):
            break

    return None


def extract_table_events(table):
    """
    Extract event names and raw date text from a year table.
    """
    events = []

    for row in table.find_all("tr"):

        cells = row.find_all(["th", "td"])

        if len(cells) < 2:
            continue

        event_name = cells[0].get_text(" ", strip=True)
        raw_date_text = cells[1].get_text(" ", strip=True)

        if not event_name or not raw_date_text:
            continue

        # Skip table header rows.
        if event_name.strip().lower() in {"event", "holiday", "occasion"}:
            continue

        if raw_date_text.strip().lower() in {"date", "dates"}:
            continue

        events.append({
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": raw_date_text
        })

    return events


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_northern_ireland():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    records = []
    date_scraped = date.today()

    headings = soup.find_all(["h2", "h3", "h4"])

    for heading in headings:

        heading_text = heading.get_text(" ", strip=True)
        academic_year = normalise_academic_year(heading_text)

        if not academic_year:
            continue

        table = get_year_table(heading)

        if table is None:
            raise ValueError(
                f"No table found for academic year {academic_year}"
            )

        events = extract_table_events(table)

        if not events:
            raise ValueError(
                f"No events extracted for academic year {academic_year}"
            )

        for event in events:

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": academic_year,
                "AUTHORITY": AUTHORITY,
                "EVENT_NAME": event["EVENT_NAME"],
                "RAW_DATE_TEXT": event["RAW_DATE_TEXT"],
                "DATE_SCRAPED": date_scraped
            })

    if not records:
        raise ValueError(
            "No academic-year headings or holiday tables were found."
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
