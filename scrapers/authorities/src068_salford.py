
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Salford school term dates, half-term holidays and bank holidays.
#
# The page contains multiple academic years, each organised into
# Autumn, Spring and Summer terms.
#
# Each term contains list items for opening dates, half-term dates,
# closing dates and, where applicable, bank holidays.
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

SOURCE_ID = "SRC068"
AUTHORITY = "Salford"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """
    Convert labels such as:
        School year 2026 to 2027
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


def get_direct_text(element):
    """
    Retrieve only the text directly belonging to an element,
    excluding text inside nested child elements.

    This avoids combining a term heading list item with all
    of its nested event list items.
    """
    return " ".join(
        str(text).strip()
        for text in element.find_all(string=True, recursive=False)
        if str(text).strip()
    ).strip()


def identify_term(text):
    """
    Identify Autumn, Spring or Summer term headings.
    """
    match = re.search(
        r"\b(Autumn|Spring|Summer)\s+term\b",
        text,
        flags=re.IGNORECASE
    )

    if match:
        return match.group(1).title()

    return None


def parse_event(text, current_term):
    """
    Identify the event type and retain its published date wording.
    """
    match = re.match(
        r"^(Opens|Half\s+term|Closes(?:\s+on)?|Bank\s+holidays?)"
        r"\s*:\s*(.+)$",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    event_type = match.group(1).lower()
    raw_date_text = match.group(2).strip()

    if event_type == "opens":
        event_name = f"{current_term} Term - Opens"

    elif event_type.startswith("half"):
        event_name = f"{current_term} Term - Half Term"

    elif event_type.startswith("closes"):
        event_name = f"{current_term} Term - Closes"

    else:
        event_name = f"{current_term} Term - Bank Holidays"

    return {
        "EVENT_NAME": event_name,
        "RAW_DATE_TEXT": raw_date_text
    }


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_salford():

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
    current_term = None
    date_scraped = date.today()

    for element in soup.find_all(["h2", "h3", "h4", "li"]):

        # Academic-year headings.
        if element.name in ["h2", "h3", "h4"]:

            heading_text = element.get_text(" ", strip=True)

            academic_year = normalise_academic_year(heading_text)

            if academic_year:
                current_academic_year = academic_year
                current_term = None

            continue

        if not current_academic_year:
            continue

        # Use direct text to distinguish term headings from
        # nested event list items.
        text = get_direct_text(element)

        if not text:
            continue

        # Term heading, e.g. "Autumn term 2026".
        term_name = identify_term(text)

        if term_name:
            current_term = term_name
            continue

        if not current_term:
            continue

        # Extract event details.
        event = parse_event(text, current_term)

        if event is None:
            continue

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
            "Check the academic-year headings and nested list structure."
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
