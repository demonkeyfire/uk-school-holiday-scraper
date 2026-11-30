
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Rhondda Cynon Taf school term dates and holidays.
#
# The source page contains tables grouped by academic year, with
# TERM, FROM and TO columns.
#
# Output is one row per published table entry, retaining the original
# date wording and the order in which entries appear on the page.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC066"
AUTHORITY = "Rhondda Cynon Taf"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """
    Convert headings such as:
        School term times 2026/2027
        School term times 2027/2028
    into YYYY/YY format.
    """
    match = re.search(
        r"\b(20\d{2})\s*[/\-]\s*(20\d{2}|\d{2})\b",
        text
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_text = match.group(2)

    if len(end_text) == 4:
        end_year = int(end_text)
    else:
        end_year = (start_year // 100) * 100 + int(end_text)

    if end_year != start_year + 1:
        return None

    return f"{start_year}/{str(end_year)[-2:]}"


def extract_table_events(table):
    """
    Extract rows from a table containing TERM, FROM and TO columns.
    """
    rows = table.find_all("tr")

    if not rows:
        return []

    # Identify the column positions from the table header.
    header_row = None
    column_indexes = {}

    for row in rows:
        cells = row.find_all(["th", "td"])

        headers = [
            cell.get_text(" ", strip=True).upper()
            for cell in cells
        ]

        if "TERM" in headers and "FROM" in headers and "TO" in headers:
            header_row = row

            column_indexes = {
                "term": headers.index("TERM"),
                "from": headers.index("FROM"),
                "to": headers.index("TO")
            }
            break

    if header_row is None:
        return []

    events = []

    header_found = False

    for row in rows:

        if row is header_row:
            header_found = True
            continue

        if not header_found:
            continue

        cells = row.find_all(["th", "td"])

        required_index = max(column_indexes.values())

        if len(cells) <= required_index:
            continue

        event_name = cells[column_indexes["term"]].get_text(
            " ", strip=True
        )

        start_date = cells[column_indexes["from"]].get_text(
            " ", strip=True
        )

        end_date = cells[column_indexes["to"]].get_text(
            " ", strip=True
        )

        if not event_name or not start_date or not end_date:
            continue

        events.append({
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": (
                f"From: {start_date}; To: {end_date}"
            )
        })

    return events


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_rhondda_cynon_taf():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    records = []
    current_academic_year = None
    date_scraped = date.today()

    # Process headings and tables in document order.
    for element in soup.find_all(
        ["h1", "h2", "h3", "h4", "table"]
    ):

        if element.name in ["h1", "h2", "h3", "h4"]:

            heading_text = element.get_text(" ", strip=True)

            academic_year = normalise_academic_year(heading_text)

            if academic_year:
                current_academic_year = academic_year

            continue

        if element.name == "table" and current_academic_year:

            events = extract_table_events(element)

            for event in events:

                records.append({
                    "SOURCE_ID": SOURCE_ID,
                    "ACADEMIC_YEAR": current_academic_year,
                    "AUTHORITY": AUTHORITY,
                    "EVENT_NAME": event["EVENT_NAME"],
                    "RAW_DATE_TEXT": event["RAW_DATE_TEXT"],
                    "DATE_SCRAPED": date_scraped
                })

    if not records:
        raise ValueError(
            "No school date records were extracted. "
            "Check the academic-year headings and TERM/FROM/TO tables."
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
