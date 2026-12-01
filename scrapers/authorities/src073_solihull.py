
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Solihull school term dates and holidays.
#
# The source publishes academic-year headings, term headings and
# date tables. Events include term starts, school holidays,
# term ends, year ends and bank holidays.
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

SOURCE_ID = "SRC073"
AUTHORITY = "Solihull"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30

EVENT_LABELS = {
    "term starts": "Term Starts",
    "term ends": "Term Ends",
    "year ends": "Term Ends",
    "school holidays": "School Holidays",
    "may day bank holiday": "Bank Holiday",
    "may bank holiday": "Bank Holiday",
}


# --------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(text):
    """
    Convert year labels into YYYY/YY format.

    Supports:
    2026 / 2027
    2026/27
    2026-2027
    2026-27
    """
    match = re.search(
        r"\b(20\d{2})\s*(?:/|-|to)\s*(20\d{2}|\d{2})\b",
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


def normalise_label(text):
    """
    Normalise table event labels.
    """
    return re.sub(r"\s+", " ", text).strip().lower()


def extract_table_records(table, academic_year, current_term):
    """
    Extract event rows from a term date table.

    The first cell is treated as the event label and the remaining
    cells are checked for date text.
    """
    records = []

    for row in table.find_all("tr"):

        cells = row.find_all(["th", "td"], recursive=False)

        if len(cells) < 2:
            continue

        label = normalise_label(
            cells[0].get_text(" ", strip=True)
        )

        if label not in EVENT_LABELS:
            continue

        event_type = EVENT_LABELS[label]

        # Usually the date is in the second cell.
        raw_date_text = " ".join(
            cell.get_text(" ", strip=True)
            for cell in cells[1:]
        ).strip()

        if not raw_date_text:
            continue

        if event_type == "Bank Holiday":
            event_name = f"{current_term} Term - Bank Holiday"
        elif event_type == "School Holidays":
            event_name = f"{current_term} Term - School Holidays"
        else:
            event_name = f"{current_term} Term - {event_type}"

        records.append({
            "SOURCE_ID": SOURCE_ID,
            "ACADEMIC_YEAR": academic_year,
            "AUTHORITY": AUTHORITY,
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": raw_date_text,
            "DATE_SCRAPED": date.today()
        })

    return records


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_solihull():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    content = soup.find("main") or soup.find("article") or soup

    records = []
    current_academic_year = None
    current_term = None

    # Process headings and tables in document order.
    for element in content.find_all(
        ["h1", "h2", "h3", "h4", "h5", "table"]
    ):

        if element.name == "table":

            if not current_academic_year or not current_term:
                continue

            records.extend(
                extract_table_records(
                    element,
                    current_academic_year,
                    current_term
                )
            )

            continue

        text = element.get_text(" ", strip=True)

        academic_year = get_academic_year(text)

        if academic_year:
            current_academic_year = academic_year
            current_term = None
            continue

        term = identify_term(text)

        if term:
            current_term = term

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
