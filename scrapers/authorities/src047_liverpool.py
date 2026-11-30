
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Liverpool school term dates and holidays from the council website.
# Academic-year headings identify the academic year, term headings identify
# the term, and individual list items contain the published events.
#
# Output is one row per event, retaining the original date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC047"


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


def extract_term_name(text):
    """Identify an Autumn, Spring or Summer term heading."""

    match = re.search(
        r"\b(Autumn|Spring|Summer)\s+Term\b",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    return match.group(1).title()


def parse_event(text, term_name):
    """Extract the event label and retain its published date wording."""

    text = re.sub(r"\s+", " ", text).strip()

    match = re.match(
        r"^([^:]+):\s*(.+)$",
        text,
    )

    if not match:
        return None

    event_type = match.group(1).strip()
    date_text = match.group(2).strip()

    if not date_text:
        return None

    return {
        "EVENT_NAME": f"{term_name} - {event_type}",
        "RAW_DATE_TEXT": date_text,
    }


# --------------------------------------------- Scraper --------------------------------------------

def scrape_liverpool():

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
    current_term = None

    # Process academic-year headings, term headings and list items
    # in their original document order.
    for element in soup.find_all([
        "h1", "h2", "h3", "h4", "li"
    ]):

        text = element.get_text(" ", strip=True)

        if element.name in ["h1", "h2", "h3", "h4"]:

            academic_year = normalise_academic_year(text)

            if academic_year:
                current_academic_year = academic_year
                current_term = None
                continue

            term_name = extract_term_name(text)

            if term_name:
                current_term = term_name

            continue

        if element.name == "li":

            if not current_academic_year or not current_term:
                continue

            event = parse_event(text, current_term)

            if event is None:
                continue

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": current_academic_year,
                "AUTHORITY": "Liverpool",
                "EVENT_NAME": event["EVENT_NAME"],
                "RAW_DATE_TEXT": event["RAW_DATE_TEXT"],
                "DATE_SCRAPED": datetime.now().date(),
            })

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError(
            "No events extracted. Check the academic-year headings, "
            "term headings and list-item structure."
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
