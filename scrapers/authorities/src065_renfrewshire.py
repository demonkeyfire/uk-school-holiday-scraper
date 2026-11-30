
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Renfrewshire school term dates, holidays and in-service days.
#
# The source page groups information by academic year and term.
# Each term contains a table with Date and Event columns.
#
# Output is one row per published event, retaining the original date wording.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC065"
AUTHORITY = "Renfrewshire"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """
    Convert headings such as:
        Term dates 2026 to 2027
        Term dates 2027 to 2028
    into YYYY/YY format.
    """
    match = re.search(
        r"\b(20\d{2})\s+to\s+(20\d{2})\b",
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


def extract_table_events(table):
    """
    Extract Date and Event values from a term table.
    """
    events = []

    header_cells = table.find("tr")

    if header_cells is None:
        return events

    headers = [
        cell.get_text(" ", strip=True).lower()
        for cell in header_cells.find_all(["th", "td"])
    ]

    # Identify the Date and Event columns.
    date_index = next(
        (i for i, value in enumerate(headers) if value == "date"),
        None
    )

    event_index = next(
        (i for i, value in enumerate(headers) if value == "event"),
        None
    )

    if date_index is None or event_index is None:
        return events

    for row in table.find_all("tr")[1:]:

        cells = row.find_all(["th", "td"])

        if len(cells) <= max(date_index, event_index):
            continue

        raw_date_text = cells[date_index].get_text(" ", strip=True)
        event_name = cells[event_index].get_text(" ", strip=True)

        if not raw_date_text or not event_name:
            continue

        events.append({
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": raw_date_text
        })

    return events


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_renfrewshire():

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

    # Process year headings and tables in document order.
    for element in soup.find_all(["h2", "h3", "h4", "table"]):

        if element.name in ["h2", "h3", "h4"]:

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
            "Check the page headings and Date/Event table structure."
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
