
# -------------------------------------------- Overview --------------------------------------------

# Retrieve North Lanarkshire school term dates and holidays.
# The page is organised by academic year, month and bullet-pointed events.
#
# Output is one row per published calendar event. Footer navigation and other
# unrelated page content are excluded.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import datetime

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC053"

MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December"
)


# -------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):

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

    match = re.fullmatch(
        rf"\s*({MONTHS})(?:\s*[-–]\s*({MONTHS}))?"
        rf"(?:\s+\d{{4}})?\s*",
        text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    return match.group(1).title()


def clean_text(element):

    return re.sub(
        r"\s+",
        " ",
        element.get_text(" ", strip=True)
    ).strip()


def identify_event_name(text, month):

    # Use descriptive wording in brackets where available.
    bracket_match = re.search(r"\(([^()]*)\)", text)

    if bracket_match:
        description = bracket_match.group(1).strip()

        if description:
            return f"{month} - {description}"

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


def is_academic_year_heading(text):
    """Check whether text contains an academic-year heading."""

    return normalise_academic_year(text) is not None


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

    # Identify the first academic-year heading.
    year_headings = []

    for heading in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):

        heading_text = clean_text(heading)

        if is_academic_year_heading(heading_text):
            year_headings.append(heading)

    if not year_headings:
        raise ValueError(
            "No academic-year headings found on the page."
        )

    # Use the parent content container of the first year heading.
    # This avoids extracting unrelated footer navigation.
    first_heading = year_headings[0]

    content_container = first_heading.find_parent("main")

    if content_container is None:
        content_container = first_heading.find_parent(
            ["article", "div"]
        )

    if content_container is None:
        content_container = soup

    # Process content in document order.
    for element in content_container.find_all([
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

            # Ignore parent list items containing nested list items.
            if element.find("li"):
                continue

            # Ignore obvious navigation or footer links.
            if len(text) < 5:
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
            "No events extracted. Check the calendar content container."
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
