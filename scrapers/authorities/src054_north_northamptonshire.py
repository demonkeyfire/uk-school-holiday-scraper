
# -------------------------------------------- Overview --------------------------------------------

# Retrieve North Northamptonshire school term dates and holidays.
# The council page is organised by academic year and term headings.
# Each term has a paragraph containing the term dates, followed by
# bullet points for holidays and bank holidays.
#
# Output is one row per published term or holiday entry, retaining
# the original date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC054"


# -------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """Convert an academic-year heading into YYYY/YY format."""

    match = re.search(
        r"\b(20\d{2})\s*[-/]\s*(20\d{2}|\d{2})\b",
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


def identify_term(text):
    """Identify an Autumn, Spring or Summer term heading."""

    match = re.search(
        r"\b(Autumn|Spring|Summer)\s+term\b",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    return match.group(1).title()


def clean_text(element):
    """Extract and normalise visible text."""

    return re.sub(
        r"\s+",
        " ",
        element.get_text(" ", strip=True)
    ).strip()


def extract_event_name(text, current_term):
    """Extract an event name from a published bullet point."""

    if ":" in text:
        event_name = text.split(":", 1)[0].strip()

        if event_name:
            return event_name

    # The term paragraph itself has no event label.
    return current_term


# --------------------------------------------- Scraper --------------------------------------------

def scrape_north_northamptonshire():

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
    term_paragraph_pending = False

    # Process headings, paragraphs and list items in document order.
    for element in soup.find_all([
        "h1", "h2", "h3", "h4", "p", "li"
    ]):

        text = clean_text(element)

        if not text:
            continue

        # Stop before the page footer and navigation.
        if text.lower().startswith("last updated"):
            break

        # Academic-year heading.
        if element.name in ["h1", "h2", "h3", "h4"]:

            academic_year = normalise_academic_year(text)

            if academic_year:
                current_academic_year = academic_year
                current_term = None
                term_paragraph_pending = False
                continue

            # Term heading.
            term_name = identify_term(text)

            if term_name:
                current_term = f"{term_name} term"
                term_paragraph_pending = True

            continue

        if not current_academic_year or not current_term:
            continue

        # The paragraph immediately following a term heading
        # contains the term start and end dates.
        if element.name == "p" and term_paragraph_pending:

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": current_academic_year,
                "AUTHORITY": "North Northamptonshire",
                "EVENT_NAME": current_term,
                "RAW_DATE_TEXT": text,
                "DATE_SCRAPED": datetime.now().date(),
            })

            term_paragraph_pending = False
            continue

        # Subsequent list items contain holidays and bank holidays.
        if element.name == "li":

            # Ignore parent list items containing nested lists.
            if element.find("li"):
                continue

            event_name = extract_event_name(
                text,
                current_term
            )

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": current_academic_year,
                "AUTHORITY": "North Northamptonshire",
                "EVENT_NAME": event_name,
                "RAW_DATE_TEXT": text,
                "DATE_SCRAPED": datetime.now().date(),
            })

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError(
            "No events extracted. Check the academic-year headings, "
            "term headings and associated paragraphs/list items."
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
