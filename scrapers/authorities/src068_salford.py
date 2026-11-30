
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Salford school term dates, half-term holidays and bank holidays.
#
# The page contains academic-year headings, followed by term headings
# and list items containing individual event paragraphs.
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

SOURCE_ID = "SRC068"
AUTHORITY = "Salford"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """
    Convert labels such as 'School year 2026 to 2027'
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


def extract_event(text, current_term):
    """
    Convert an individual event paragraph into an event record.
    """
    text = text.replace("\xa0", " ").strip()

    match = re.match(
        r"^(Opens|Half\s+term|Closes(?:\s+on)?|Bank\s+holidays?)"
        r"\s*:\s*(.+)$",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    event_type = re.sub(r"\s+", " ", match.group(1).lower())
    raw_date_text = match.group(2).strip()

    if event_type == "opens":
        event_name = f"{current_term} Term - Term Starts"

    elif event_type == "half term":
        event_name = f"{current_term} Term - Half Term"

    elif event_type.startswith("closes"):
        event_name = f"{current_term} Term - Term Ends"

    elif event_type.startswith("bank holiday"):
        event_name = f"{current_term} Term - Bank Holidays"

    else:
        return None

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

    # Process the page in document order.
    for element in soup.find_all(["h2", "p"]):

        text = element.get_text(" ", strip=True)
        text = text.replace("\xa0", " ").strip()

        if not text:
            continue

        # Academic-year headings.
        if element.name == "h2":

            current_academic_year = normalise_academic_year(text)
            current_term = None

            continue

        if not current_academic_year:
            continue

        # Term headings.
        term_name = identify_term(text)

        if term_name:
            current_term = term_name
            continue

        if not current_term:
            continue

        # Ignore paragraphs outside event list items.
        if element.find_parent("li") is None:
            continue

        event = extract_event(text, current_term)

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
            "Check the academic-year headings and event paragraphs."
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
