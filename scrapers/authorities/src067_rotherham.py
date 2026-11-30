
# -------------------------------------------- Overview --------------------------------------------

# Retrieve Rotherham school term dates and bank holidays.
#
# The landing page links to individual academic-year pages.
# Each page contains Autumn, Spring and Summer term sections,
# followed by a Bank Holidays section.
#
# Output is one row per event, retaining the published date wording.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC067"
AUTHORITY = "Rotherham"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30


# --------------------------------------------- Helpers ---------------------------------------------

def normalise_academic_year(text):
    """
    Convert labels such as 'School Year 2026 to 2027'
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


def get_academic_year_pages(soup, landing_url):
    """
    Discover academic-year pages linked from the landing page.
    Include the landing page itself if it contains an academic year.
    """
    year_pages = {}

    # The landing page may itself contain an academic-year section.
    for heading in soup.find_all(["h1", "h2", "h3"]):
        academic_year = normalise_academic_year(
            heading.get_text(" ", strip=True)
        )

        if academic_year:
            year_pages[academic_year] = landing_url

    # Discover links to the other academic-year pages.
    for link in soup.find_all("a", href=True):
        link_text = link.get_text(" ", strip=True)
        academic_year = normalise_academic_year(link_text)

        if academic_year:
            page_url = urljoin(landing_url, link["href"])
            year_pages[academic_year] = page_url

    return year_pages



def extract_year_events(soup, academic_year):
    """
    Extract term dates and bank holidays from an academic-year page.

    Term paragraphs contain three separate events:
        Term start date
        Half-term date range
        Term end date

    Bank holidays are extracted from list items beneath the
    Bank Holidays heading.
    """
    events = []
    current_term = None
    in_bank_holidays = False

    for element in soup.find_all(["h2", "h3", "h4", "p", "li"]):

        text = element.get_text(" ", strip=True)
        text = text.replace("\xa0", " ").strip()

        if not text:
            continue

        if element.name in ["h2", "h3", "h4"]:

            heading_year = normalise_academic_year(text)

            if heading_year and heading_year != academic_year:
                break

            term_match = re.search(
                r"\b(Autumn|Spring|Summer)\s+Term\b",
                text,
                flags=re.IGNORECASE
            )

            if term_match:
                current_term = term_match.group(1).title()
                in_bank_holidays = False
                continue

            if re.search(r"\bBank Holidays\b", text, re.IGNORECASE):
                current_term = None
                in_bank_holidays = True
                continue

            continue

        # ------------------------------------------------
        # Term dates
        # ------------------------------------------------

        if element.name == "p" and current_term:

            # Locate the half-term and term-end labels.
            markers = list(
                re.finditer(
                    r"\b(Half\s*Term|Term\s*Ends?)\s*:",
                    text,
                    flags=re.IGNORECASE
                )
            )

            # Text before the first marker is the term start date.
            if markers:
                term_start = text[:markers[0].start()].strip()

                if term_start:
                    events.append({
                        "EVENT_NAME": f"{current_term} Term - Term Starts",
                        "RAW_DATE_TEXT": term_start
                    })

                # Extract each labelled date range.
                for i, marker in enumerate(markers):

                    start = marker.end()

                    end = (
                        markers[i + 1].start()
                        if i + 1 < len(markers)
                        else len(text)
                    )

                    raw_date_text = text[start:end].strip()

                    label = marker.group(1).lower()

                    if "half" in label:
                        event_name = f"{current_term} Term - Half Term"
                    else:
                        event_name = f"{current_term} Term - Term Ends"

                    if raw_date_text:
                        events.append({
                            "EVENT_NAME": event_name,
                            "RAW_DATE_TEXT": raw_date_text
                        })

            else:
                # Retain an unexpected paragraph rather than silently
                # discarding it. It can be reviewed during validation.
                events.append({
                    "EVENT_NAME": f"{current_term} Term - Unclassified",
                    "RAW_DATE_TEXT": text
                })

        # ------------------------------------------------
        # Bank holidays
        # ------------------------------------------------

        elif element.name == "li" and in_bank_holidays:

            match = re.match(
                r"^(.+?)\s*:\s*(.+)$",
                text
            )

            if not match:
                continue

            holiday_name = match.group(1).strip()
            raw_date_text = match.group(2).strip()

            # Exclude page-navigation links.
            if holiday_name.lower() in {
                "previous page",
                "next page"
            }:
                continue

            events.append({
                "EVENT_NAME": f"Bank Holiday - {holiday_name}",
                "RAW_DATE_TEXT": raw_date_text
            })

    return events


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_rotherham():

    landing_url = get_source_url(SOURCE_ID)

    response = requests.get(
        landing_url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()

    landing_soup = BeautifulSoup(response.text, "html.parser")

    year_pages = get_academic_year_pages(
        landing_soup,
        response.url
    )

    if not year_pages:
        raise ValueError(
            "No academic-year pages were found on the Rotherham website."
        )

    records = []
    date_scraped = date.today()

    # Process academic years in chronological order.
    for academic_year, page_url in sorted(year_pages.items()):

        page_response = requests.get(
            page_url,
            headers=HEADERS,
            timeout=TIMEOUT
        )
        page_response.raise_for_status()

        page_soup = BeautifulSoup(
            page_response.text,
            "html.parser"
        )

        events = extract_year_events(
            page_soup,
            academic_year
        )

        if not events:
            raise ValueError(
                f"No term or bank holiday records extracted for "
                f"{academic_year} from {page_url}"
            )

        for event in events:

            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": academic_year,
                "AUTHORITY": AUTHORITY,
                "EVENT_NAME": event["EVENT_NAME"],
                "RAW_DATE_TEXT": event["RAW_DATE_TEXT"],
                "DATE_SCRAPED": date_scraped
            })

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
