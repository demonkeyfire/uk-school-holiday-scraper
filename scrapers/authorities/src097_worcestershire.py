
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Worcestershire school term and holiday dates from the council's published page.
# The output is one row per event, retaining the published date wording and both
# school closing and reopening dates where supplied.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC097"


# -------------------------------------------- Helpers ---------------------------------------------

def normalise_text(element):
    """Extract text while normalising whitespace."""
    return re.sub(
        r"\s+",
        " ",
        element.get_text(" ", strip=True)
    ).strip()


def get_academic_year(heading_text):
    """Extract an academic year from a heading such as 'Academic Year 2026 to 2027'."""

    match = re.search(
        r"\b(20\d{2})\s+to\s+(20\d{2})\b",
        heading_text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_year = int(match.group(2))

    return f"{start_year}/{str(end_year)[-2:]}"


def get_table_headers(header_row):
    """Return normalised table header labels."""
    cells = header_row.find_all(["th", "td"], recursive=False)

    return [
        normalise_text(cell).lower()
        for cell in cells
    ]


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_worcestershire():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers={"User-Agent": "SchoolHolidayResearch/1.0"},
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    content = soup.find("main") or soup.find("article") or soup

    records = []

    # Process tables in page order.
    for table in content.find_all("table"):

        # Academic year is provided by the preceding heading.
        heading = table.find_previous("h2")

        if heading is None:
            continue

        academic_year = get_academic_year(normalise_text(heading))

        if academic_year is None:
            continue

        rows = table.find_all("tr")

        if not rows:
            continue

        # Identify the table type from its column headings.
        header_index = None
        headers = None

        for index, row in enumerate(rows):

            candidate_headers = get_table_headers(row)

            if not candidate_headers:
                continue

            if (
                "holiday" in candidate_headers
                and (
                    "school closes on" in candidate_headers
                    or "date" in candidate_headers
                )
            ):
                header_index = index
                headers = candidate_headers
                break

        if header_index is None:
            continue

        # Identify the relevant columns.
        holiday_index = headers.index("holiday")

        closes_index = (
            headers.index("school closes on")
            if "school closes on" in headers
            else None
        )

        reopens_index = (
            headers.index("school re-opens on")
            if "school re-opens on" in headers
            else None
        )

        date_index = (
            headers.index("date")
            if "date" in headers
            else None
        )

        # Extract the data rows.
        for row in rows[header_index + 1:]:

            cells = row.find_all(["th", "td"], recursive=False)

            if len(cells) <= holiday_index:
                continue

            event_name = normalise_text(cells[holiday_index])

            if not event_name or event_name.lower() == "holiday":
                continue

            raw_date_parts = []

            if closes_index is not None and closes_index < len(cells):
                closes_text = normalise_text(cells[closes_index])

                if closes_text:
                    raw_date_parts.append(
                        f"School closes on: {closes_text}"
                    )

            if reopens_index is not None and reopens_index < len(cells):
                reopens_text = normalise_text(cells[reopens_index])

                if reopens_text:
                    raw_date_parts.append(
                        f"School re-opens on: {reopens_text}"
                    )

            if date_index is not None and date_index < len(cells):
                date_text = normalise_text(cells[date_index])

                if date_text:
                    raw_date_parts.append(
                        f"Date: {date_text}"
                    )

            if not raw_date_parts:
                continue

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": academic_year,
                "AUTHORITY": "Worcestershire",
                "EVENT_NAME": event_name,
                "RAW_DATE_TEXT": "; ".join(raw_date_parts),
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
