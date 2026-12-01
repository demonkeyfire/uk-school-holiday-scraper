
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Walsall school term and holiday dates from the council website.
# Each academic year is published in a separate HTML table.
# The academic year is held in the table caption.
# Output is one row per event, retaining the published date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC087"
AUTHORITY = "Walsall"

OUTPUT_COLUMNS = [
    "SOURCE_ID",
    "ACADEMIC_YEAR",
    "AUTHORITY",
    "EVENT_NAME",
    "RAW_DATE_TEXT",
    "DATE_SCRAPED",
]


# -------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(text):
    """Extract an academic year from table caption text."""

    match = re.search(
        r"\b(20\d{2})\s*/\s*(\d{2}|20\d{2})\b",
        text
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_year_text = match.group(2)

    if len(end_year_text) == 2:
        end_year = int(str(start_year)[:2] + end_year_text)
    else:
        end_year = int(end_year_text)

    if end_year != start_year + 1:
        return None

    return f"{start_year}/{str(end_year)[-2:]}"


def get_column_indices(table):
    """Identify the relevant columns from the table header."""

    header_row = table.find("tr")

    if header_row is None:
        return None

    headers = [
        cell.get_text(" ", strip=True).strip().lower()
        for cell in header_row.find_all(["th", "td"], recursive=False)
    ]

    indices = {}

    for index, header in enumerate(headers):

        if header == "term":
            indices["term"] = index

        elif header == "starts":
            indices["starts"] = index

        elif "half-term" in header or "half term" in header:
            indices["half_term"] = index

        elif header == "ends":
            indices["ends"] = index

    required = {"term", "starts", "half_term", "ends"}

    if not required.issubset(indices):
        return None

    return indices


def extract_cell_text(row, index):
    """Extract text from a table cell by column index."""

    cells = row.find_all(["th", "td"], recursive=False)

    if index >= len(cells):
        return ""

    return cells[index].get_text(" ", strip=True)


# --------------------------------------------- Scraper --------------------------------------------

def scrape_walsall():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers={"User-Agent": "SchoolHolidayResearch/1.0"},
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    events = []

    for table in soup.find_all("table"):

        # The academic year is held in the table caption.
        caption = table.find("caption")

        if caption is None:
            continue

        academic_year = get_academic_year(
            caption.get_text(" ", strip=True)
        )

        if academic_year is None:
            continue

        column_indices = get_column_indices(table)

        if column_indices is None:
            continue

        # Extract each term row.
        for row in table.find_all("tr"):

            term = extract_cell_text(
                row,
                column_indices["term"]
            )

            if term.strip().lower() == "term":
                continue

            starts = extract_cell_text(
                row,
                column_indices["starts"]
            )

            half_term = extract_cell_text(
                row,
                column_indices["half_term"]
            )

            ends = extract_cell_text(
                row,
                column_indices["ends"]
            )

            if not term:
                continue

            term = term.strip().title()

            if starts:
                events.append({
                    "SOURCE_ID": SOURCE_ID,
                    "ACADEMIC_YEAR": academic_year,
                    "AUTHORITY": AUTHORITY,
                    "EVENT_NAME": f"{term} Term Starts",
                    "RAW_DATE_TEXT": starts,
                    "DATE_SCRAPED": date.today(),
                })

            if half_term:
                events.append({
                    "SOURCE_ID": SOURCE_ID,
                    "ACADEMIC_YEAR": academic_year,
                    "AUTHORITY": AUTHORITY,
                    "EVENT_NAME": f"{term} Half Term Holiday",
                    "RAW_DATE_TEXT": half_term,
                    "DATE_SCRAPED": date.today(),
                })

            if ends:
                events.append({
                    "SOURCE_ID": SOURCE_ID,
                    "ACADEMIC_YEAR": academic_year,
                    "AUTHORITY": AUTHORITY,
                    "EVENT_NAME": f"{term} Term Ends",
                    "RAW_DATE_TEXT": ends,
                    "DATE_SCRAPED": date.today(),
                })

    if not events:
        raise ValueError(
            "No Walsall term-date events were extracted. "
            "Check the table captions and column headings."
        )

    return pd.DataFrame(events, columns=OUTPUT_COLUMNS)
