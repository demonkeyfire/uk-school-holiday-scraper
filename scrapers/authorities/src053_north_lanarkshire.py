
# -------------------------------------------- Overview --------------------------------------------

# Retrieve North Lanarkshire school term dates and holidays.
# The council page is organised by academic year, month and bullet-pointed events.
#
# Output is one row per published bullet point, retaining the original date text.
# This includes pupil return dates, school closure dates, in-service days,
# public holidays and holiday periods.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC053"


# -------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """Convert an academic-year heading into YYYY/YY format."""

    match = re.search(
        r"\b(20\d{2})\s*[-/]\s*(20\d{2})\b",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_year = int(match.group(2))

    return f"{start_year}/{str(end_year)[-2:]}"


def identify_month_heading(text):
    """Identify a month heading, including headings spanning two months."""

    months = (
        "January|February|March|April|May|June|July|August|"
        "September|October|November|December"
    )

    match = re.fullmatch(
        rf"\s*({months})(?:\s*[-–]\s*({months}))?"
        rf"(?:\s+\d{{4}})?\s*",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    month = match.group(1).title()

    if match.group(2):
        month += " - " + match.group(2).title()

    return month


def clean_text(element):
    """Extract and normalise visible text."""

    return re.sub(
        r"\s+",
        " ",
        element.get_text(" ", strip=True)
    ).strip()


def identify_event_name(text, month):
    """
    Assign a descriptive event name using the wording of the bullet point.

    The original bullet text is retained separately in RAW_DATE_TEXT.
    """

    # Use descriptive wording in brackets where available.
    bracket_match = re.search(r"\(([^()]*)\)", text)

    if bracket_match:
        description = bracket_match.group(1).strip()

        if description:
            return f"{month} - {description}"

    # Otherwise classify common event wording.
    patterns = [
        (r"\bschools close\b", "School closure"),
        (r"\bschools return\b", "Pupil return"),
        (r"\breturn date for pupils\b", "Pupil return"),
        (r"\breturn date for teachers\b", "Teacher return"),
        (r"\bin[\s-]?service day\b", "In-service day"),
        (r"\bholiday\b", "Holiday"),
        (r"\bweekend\b", "Weekend holiday"),
        (r"\bbreak\b", "School break"),
    ]

    for pattern, label in patterns:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return f"{month} - {label}"

    return f"{month} - School date"


# --------------------------------------------- Scraper --------------------------------------------

def scrape_north_lanarkshire():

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
    current_month = None

    # Process academic-year headings, month headings and list items
    # in their original document order.
    for element in soup.find_all([
        "h1", "h2", "h3", "h4", "h5", "h6", "li"
    ]):

        text = clean_text(element)

        if not text:
            continue

        if element.name in ["h1", "h2", "h3", "h4", "h5", "h6"]:

            academic_year = normalise_academic_year(text)

            if academic_year:
                current_academic_year = academic_year
                current_month = None
                continue

            month = identify_month_heading(text)

            if month:
                current_month = month

            continue

        if element.name == "li":

            if not current_academic_year or not current_month:
                continue

            # Avoid extracting a parent list item containing nested
            # list items as well as the individual child events.
            if element.find("li"):
                continue

            event_name = identify_event_name(
                text,
                current_month
            )

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": current_academic_year,
                "AUTHORITY": "North Lanarkshire",
                "EVENT_NAME": event_name,
                "RAW_DATE_TEXT": text,
                "DATE_SCRAPED": datetime.now().date(),
            })

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError(
            "No events extracted. Check the academic-year headings, "
            "month headings and list-item structure."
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
