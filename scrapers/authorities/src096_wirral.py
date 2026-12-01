
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Wirral school term and holiday dates from the council's published page.
# The output is one row per event, retaining the source's event labels and raw date text.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC096"


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_wirral():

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

    # Each academic-year term is represented by an h2 followed by a table.
    for heading in content.find_all("h2"):

        heading_text = re.sub(
            r"\s+",
            " ",
            heading.get_text(" ", strip=True)
        ).strip()

        year_match = re.search(
            r"\b(autumn|spring|summer)\s+term\s+(\d{4})\b",
            heading_text,
            flags=re.IGNORECASE
        )

        if not year_match:
            continue

        term = year_match.group(1).lower()
        year = int(year_match.group(2))

        if term == "autumn":
            start_year = year
        else:
            start_year = year - 1

        academic_year = f"{start_year}/{str(start_year + 1)[-2:]}"

        # Find the next table belonging to this heading.
        table = heading.find_next("table")

        if table is None:
            continue

        # Ensure the table belongs to this heading rather than a later section.
        next_heading = heading.find_next("h2")

        if next_heading and table.find_previous("h2") != heading:
            continue

        for row in table.find_all("tr"):

            event_cell = row.find("th")
            date_cell = row.find("td")

            if event_cell is None or date_cell is None:
                continue

            event_name = re.sub(
                r"\s+",
                " ",
                event_cell.get_text(" ", strip=True)
            ).strip()

            raw_date_text = re.sub(
                r"\s+",
                " ",
                date_cell.get_text(" ", strip=True)
            ).strip()

            if not event_name or not raw_date_text:
                continue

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
