
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Staffordshire school term and holiday events from the council website.
# Output is one row per event, retaining the published date wording.


# --------------------------------------------- Input ----------------------------------------------

import re
from datetime import date

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


SOURCE_ID = "SRC081"
AUTHORITY = "Staffordshire"

OUTPUT_COLUMNS = [
    "SOURCE_ID",
    "ACADEMIC_YEAR",
    "AUTHORITY",
    "EVENT_NAME",
    "RAW_DATE_TEXT",
    "DATE_SCRAPED",
]


# -------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(term, year):
    """Derive the academic year from the term season and calendar year."""

    start_year = year if term == "Autumn" else year - 1

    return f"{start_year}/{str(start_year + 1)[-2:]}"


def classify_event(label, term, holiday_number):
    """Standardise event names while retaining the source's event meaning."""

    label = label.strip().rstrip(":")
    label_lower = label.lower()

    if "inset" in label_lower:
        return "Inset Day"

    if "term starts" in label_lower:
        return f"{term} Term Starts"

    if "term ends" in label_lower:
        return f"{term} Term Ends"

    if "may day" in label_lower:
        return "May Day"

    if "easter sunday" in label_lower:
        return "Easter Sunday"

    if label_lower == "holiday":
        holiday_names = {
            "Autumn": [
                "Autumn Half Term",
                "Christmas Holiday",
            ],
            "Spring": [
                "Spring Half Term",
                "Easter Holiday",
            ],
            "Summer": [
                "Summer Half Term",
                "Summer Holiday",
            ],
        }

        names = holiday_names.get(term, [])

        if holiday_number <= len(names):
            return names[holiday_number - 1]

        return f"{term} Term Holiday"

    return label


def extract_event_text(list_item):
    """Extract the text from a list item."""

    return " ".join(list_item.stripped_strings).strip()


def parse_event(text, term, holiday_number):
    """Split a published event into its event name and raw date text."""

    if ":" in text:
        label, raw_date_text = text.split(":", 1)
        event_name = classify_event(label, term, holiday_number)
    else:
        event_name = classify_event(text, term, holiday_number)
        raw_date_text = text

    raw_date_text = raw_date_text.strip()

    if not raw_date_text:
        return None

    return event_name, raw_date_text


# --------------------------------------------- Scraper --------------------------------------------

def scrape_staffordshire():

    url = get_source_url(SOURCE_ID)

    response = requests.get(
        url,
        headers={"User-Agent": "SchoolHolidayResearch/1.0"},
        timeout=30
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Restrict extraction to the main page content where possible.
    content = (
        soup.find("main")
        or soup.find("article")
        or soup.body
        or soup
    )

    events = []
    current_term = None
    current_year = None
    holiday_number = 0

    # Process headings and list items in their original page order.
    for element in content.find_all(
        ["h1", "h2", "h3", "h4", "li"]
    ):

        if element.name in ["h1", "h2", "h3", "h4"]:

            heading = element.get_text(" ", strip=True)

            match = re.search(
                r"\b(Autumn|Spring|Summer)\s+Term\s+(\d{4})\b",
                heading,
                flags=re.IGNORECASE
            )

            if match:
                current_term = match.group(1).title()
                current_year = int(match.group(2))
                holiday_number = 0

            continue

        if current_term is None or current_year is None:
            continue

        text = extract_event_text(element)

        if not text or len(text) > 300:
            continue

        # Only process items that look like published events.
        if not re.search(
            r"\b(inset|term starts|term ends|holiday|may day|easter sunday)\b",
            text,
            flags=re.IGNORECASE
        ):
            continue

        if re.match(r"^\s*Holiday\s*:", text, flags=re.IGNORECASE):
            holiday_number += 1

        parsed = parse_event(text, current_term, holiday_number)

        if parsed is None:
            continue

        event_name, raw_date_text = parsed

        academic_year = get_academic_year(
            current_term,
            current_year
        )

        events.append({
            "SOURCE_ID": SOURCE_ID,
            "ACADEMIC_YEAR": academic_year,
            "AUTHORITY": AUTHORITY,
            "EVENT_NAME": event_name,
            "RAW_DATE_TEXT": raw_date_text,
            "DATE_SCRAPED": date.today(),
        })

    if not events:
        raise ValueError(
            "No Staffordshire term-date events were extracted. "
            "The council page structure may have changed."
        )

    return pd.DataFrame(events, columns=OUTPUT_COLUMNS)
