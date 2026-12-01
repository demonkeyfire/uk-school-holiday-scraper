
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Sefton school term dates and half-term holidays.
#
# The source contains one table per academic year. Each table has
# Autumn, Spring and Summer columns, with rows for:
# - Term Commences
# - Half Term Holiday
# - Term Ends
#
# Output is one row per event, retaining the original date wording.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC071"
AUTHORITY = "Sefton"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30

TERM_NAMES = ["Autumn", "Spring", "Summer"]

EVENT_LABELS = {
    "term commences": "Term Starts",
    "half term holiday": "Half Term",
    "term ends": "Term Ends"
}


# --------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(text):
    """
    Convert a published year range into YYYY/YY format.

    Supports formats such as:
    2026 - 2027
    2026/27
    2026-27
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


def normalise_label(text):
    """
    Normalise table row labels for matching.
    """
    return re.sub(r"\s+", " ", text).strip().lower()


def extract_table_records(table, academic_year):
    """
    Extract term events from an individual academic-year table.
    """
    records = []

    rows = table.find_all("tr")

    if not rows:
        return records

    # Identify the term columns from the table header.
    headers = [
        cell.get_text(" ", strip=True)
        for cell in rows[0].find_all(["th", "td"], recursive=False)
    ]

    term_columns = {}

    for index, header in enumerate(headers):

        for term in TERM_NAMES:
            if term.lower() in header.lower():
                term_columns[term] = index

    if not term_columns:
        return records

    # Process the event rows.
    for row in rows[1:]:

        cells = [
            cell.get_text(" ", strip=True)
            for cell in row.find_all(["th", "td"], recursive=False)
        ]

        if len(cells) < 2:
            continue

        event_label = normalise_label(cells[0])

        if event_label not in EVENT_LABELS:
            continue

        event_type = EVENT_LABELS[event_label]

        for term, column_index in term_columns.items():

            if column_index >= len(cells):
                continue

            raw_date_text = cells[column_index].strip()

            if not raw_date_text:
                continue

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": academic_year,
                "AUTHORITY": AUTHORITY,
                "EVENT_NAME": f"{term} Term - {event_type}",
                "RAW_DATE_TEXT": raw_date_text,
                "DATE_SCRAPED": date.today()
            })

    return records


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_sefton():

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

    # Process headings, paragraphs and tables in document order.
    content = soup.find("main") or soup.find("article") or soup

    for element in content.find_all(
        ["h1", "h2", "h3", "h4", "p", "table"]
    ):

        if element.name == "table":

            if not current_academic_year:
                continue

            records.extend(
                extract_table_records(
                    element,
                    current_academic_year
                )
            )

        else:

            text = element.get_text(" ", strip=True)

            academic_year = get_academic_year(text)

            if academic_year:
                current_academic_year = academic_year

    if not records:
        raise ValueError(
            "No school date records were extracted. "
            "Check the academic-year headings and table structure."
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
