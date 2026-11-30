
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Redbridge school term dates and half-term breaks.
# The page is organised by academic year, with term headings and
# bullet-pointed date ranges beneath each term.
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

SOURCE_ID = "SRC064"
AUTHORITY = "Redbridge"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """
    Convert labels such as:
        Term dates for 2026 to 2027
        Term dates for 2026/2027
    into 2026/27.
    """
    match = re.search(
        r"\b(20\d{2})\s*(?:to|[-/])\s*(20\d{2}|\d{2})\b",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_text = match.group(2)

    end_year = (
        int(end_text)
        if len(end_text) == 4
        else (start_year // 100) * 100 + int(end_text)
    )

    if end_year != start_year + 1:
        return None

    return f"{start_year}/{str(end_year)[-2:]}"


def identify_term(text):
    """
    Identify the term name from a heading.
    """
    match = re.search(
        r"\b(Autumn|Spring|Summer)\s+term\b",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).title()

    return None


def extract_events_from_term(heading, academic_year):
    """
    Extract the term date range and half-term break from the
    list items following a term heading, stopping at the next heading.
    """
    term_name = identify_term(heading.get_text(" ", strip=True))

    if not term_name:
        return []

    events = []

    for element in heading.find_all_next():

        if element.name in ["h2", "h3", "h4"]:
            break

        if element.name != "li":
            continue

        raw_date_text = element.get_text(" ", strip=True)

        if not raw_date_text:
            continue

        # The first list item is the term date range.
        if not any(
            word in raw_date_text.lower()
            for word in ["half term", "half-term"]
        ):
            event_name = f"{term_name} term"

        else:
            event_name = f"{term_name} term - Half term break"

        events.append({
            "SOURCE_ID": SOURCE_ID,
            "ACADEMIC_YEAR": academic_year,
            "AUTHORITY": AUTHORITY,
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": raw_date_text,
            "DATE_SCRAPED": date.today()
        })

    return events


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_redbridge():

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

    for heading in soup.find_all(["h2", "h3", "h4"]):

        heading_text = heading.get_text(" ", strip=True)

        # Academic-year heading.
        academic_year = normalise_academic_year(heading_text)

        if academic_year:
            current_academic_year = academic_year
            continue

        # Term heading.
        if current_academic_year and identify_term(heading_text):

            records.extend(
                extract_events_from_term(
                    heading,
                    current_academic_year
                )
            )

    if not records:
        raise ValueError(
            "No term or half-term records were extracted from the page."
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
