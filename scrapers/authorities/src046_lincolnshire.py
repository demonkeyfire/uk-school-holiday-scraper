
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Lincolnshire school term dates and holidays from the council website.
# The page contains separate Autumn, Spring and Summer tables for each
# academic year, with event name, start date and end date columns.
#
# Output is one row per event, retaining the published date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC046"


# -------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """Convert an academic-year heading into YYYY/YY format."""

    match = re.search(
        r"\b(20\d{2})\s*(?:-|/|to)\s*(20\d{2}|\d{2})\b",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_text = match.group(2)

    if len(end_text) == 2:
        end_year = (start_year // 100) * 100 + int(end_text)

        if end_year < start_year:
            end_year += 100
    else:
        end_year = int(end_text)

    return f"{start_year}/{str(end_year)[-2:]}"


def clean_cell_text(cell):
    """Extract clean text from a table cell."""

    return re.sub(
        r"\s+",
        " ",
        cell.get_text(" ", strip=True)
    ).strip()


def extract_table_events(table, academic_year):
    """Extract event rows from an academic-year table."""

    events = []

    for row in table.find_all("tr"):

        cells = row.find_all(["td", "th"], recursive=False)

        if len(cells) < 3:
            continue

        event_name, start_date, end_date = [
            clean_cell_text(cell) for cell in cells[:3]
        ]

        # Ignore table headings.
        if (
            not event_name
            or event_name.lower() in ["autumn", "spring", "summer"]
            or start_date.lower() == "starts"
            or end_date.lower() == "ends"
        ):
            continue

        # Ignore rows without any date information.
        if not start_date and not end_date:
            continue

        raw_date_parts = []

        if start_date:
            raw_date_parts.append(f"Starts: {start_date}")

        if end_date:
            raw_date_parts.append(f"Ends: {end_date}")

        events.append({
            "SOURCE_ID": SOURCE_ID,
            "ACADEMIC_YEAR": academic_year,
            "AUTHORITY": "Lincolnshire",
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": "; ".join(raw_date_parts),
            "DATE_SCRAPED": datetime.now().date(),
        })

    return events


# --------------------------------------------- Scraper --------------------------------------------

def scrape_lincolnshire():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers={
            "User-Agent": "SchoolHolidayResearch/1.0"
        },
        timeout=30,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    records = []
    current_academic_year = None

    # Process year headings and tables in document order.
    for element in soup.find_all([
        "h1", "h2", "h3", "h4", "h5", "h6", "table"
    ]):

        if element.name != "table":

            heading_text = element.get_text(" ", strip=True)
            academic_year = normalise_academic_year(heading_text)

            if academic_year:
                current_academic_year = academic_year

            continue

        if current_academic_year is None:
            continue

        records.extend(
            extract_table_events(
                element,
                current_academic_year
            )
        )

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError(
            "No events extracted. Check the page headings and table structure."
        )

    df = df.drop_duplicates(
        subset=[
            "SOURCE_ID",
            "ACADEMIC_YEAR",
            "EVENT_NAME",
            "RAW_DATE_TEXT",
        ]
    ).reset_index(drop=True)

    return df
