
# -------------------------------------------- Overview --------------------------------------------

# Retrieve South Lanarkshire school holiday and in-service dates.
#
# The council publishes a separate page for each academic year.
# Each page is organised by month, with individual events in list items.
#
# The scraper discovers linked academic-year pages and extracts:
# - Teacher and pupil return dates
# - In-service days
# - School holiday periods
# - Public and local holidays
# - School closure dates
# - Lanark-specific local holiday exceptions
#
# Output is one row per published event, retaining the original date text.


# --------------------------------------------- Imports ---------------------------------------------

import re
from datetime import date
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

from scrapers.source_config import get_source_url


# ---------------------------------------------- Config ---------------------------------------------

SOURCE_ID = "SRC077"
AUTHORITY = "South Lanarkshire"

HEADERS = {
    "User-Agent": "SchoolHolidayResearch/1.0"
}

TIMEOUT = 30

MONTHS = (
    "January|February|March|April|May|June|July|August|"
    "September|October|November|December"
)

DATE_PATTERN = re.compile(
    rf"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)?"
    rf"\s*\d{{1,2}}(?:st|nd|rd|th)?"
    rf"\s+(?:{MONTHS})\b",
    flags=re.IGNORECASE
)


# --------------------------------------------- Helpers ---------------------------------------------

def get_academic_year(text):
    """
    Extract an academic year from text.

    Supports formats such as:
    2026/27
    2026-27
    2026 to 2027
    """
    match = re.search(
        r"\b(20\d{2})\s*(?:/|-|to)\s*(20\d{2}|\d{2})\b",
        text,
        flags=re.IGNORECASE
    )

    if not match:
        return None

    start_year = int(match.group(1))
    end_text = match.group(2)

    if len(end_text) == 2:
        end_year = (start_year // 100) * 100 + int(end_text)
    else:
        end_year = int(end_text)

    if end_year != start_year + 1:
        return None

    return f"{start_year}/{str(end_year)[-2:]}"


def get_page_year(soup):
    """
    Identify the academic year from the page heading.
    """
    for heading in soup.find_all(["h1", "h2", "h3"]):

        text = heading.get_text(" ", strip=True)

        if "school holidays" not in text.lower():
            continue

        academic_year = get_academic_year(text)

        if academic_year:
            return academic_year

    return None


def discover_year_pages(session, start_url):
    """
    Discover linked academic-year pages by following the council's
    previous/next school holiday navigation.
    """
    year_pages = {}
    pages_to_visit = [start_url]
    visited_urls = set()

    while pages_to_visit:

        page_url = pages_to_visit.pop(0)

        if page_url in visited_urls:
            continue

        visited_urls.add(page_url)

        response = session.get(
            page_url,
            headers=HEADERS,
            timeout=TIMEOUT
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        academic_year = get_page_year(soup)

        if academic_year:
            year_pages[academic_year] = response.url

        # Follow links to other academic-year holiday pages.
        for link in soup.find_all("a", href=True):

            link_text = link.get_text(" ", strip=True)
            href = link["href"]

            combined_text = f"{link_text} {href}"

            if "school holidays" not in combined_text.lower():
                continue

            if not get_academic_year(combined_text):
                continue

            next_url = urljoin(response.url, href)

            if next_url not in visited_urls:
                pages_to_visit.append(next_url)

    return year_pages


def classify_event(text):
    """
    Create an event name from the published event description.
    """
    lower_text = text.lower()

    # Use descriptions in parentheses where available.
    description = re.search(r"\(([^)]+)\)", text)

    if description:
        label = description.group(1).strip()
        label = re.sub(r"\s+", " ", label)

        if "in-service" in label.lower():
            return "In-service Day"

        if "holiday" in label.lower() or "break" in label.lower():
            return label.title()

    if "teachers return" in lower_text:
        return "Teachers Return"

    if "in-service" in lower_text:
        return "In-service Day"

    if "pupils return" in lower_text:
        return "Pupils Return"

    if "schools close" in lower_text:
        return "Schools Close"

    if "good friday" in lower_text:
        return "Good Friday"

    if "easter monday" in lower_text:
        return "Easter Monday"

    if "local holiday" in lower_text:
        return "Local Holiday"

    if "may day" in lower_text:
        return "May Day Holiday"

    if "september weekend" in lower_text:
        return "September Weekend Holiday"

    if "october break" in lower_text:
        return "October Break"

    if "february break" in lower_text:
        return "February Break"

    if "spring break" in lower_text:
        return "Spring Break"

    if "summer break" in lower_text:
        return "Summer Break"

    if "christmas" in lower_text or "new year" in lower_text:
        return "Christmas and New Year Break"

    return "School Holiday / Closure"


def extract_month_events(soup, academic_year):
    """
    Extract events from the month headings and associated list items.
    """
    content = soup.find("main") or soup.find("article") or soup

    records = []
    current_month = None
    date_scraped = date.today()

    for element in content.find_all(
        ["h1", "h2", "h3", "h4", "li", "p"]
    ):

        text = re.sub(
            r"\s+",
            " ",
            element.get_text(" ", strip=True)
        ).strip()

        if not text:
            continue

        if element.name in ["h1", "h2", "h3", "h4"]:

            # Ignore academic-year headings.
            if get_academic_year(text):
                continue

            month_match = re.match(
                rf"^({MONTHS})\b",
                text,
                flags=re.IGNORECASE
            )

            if month_match:
                current_month = month_match.group(1).title()

            continue

        # Ignore paragraphs nested inside list items.
        if element.name == "p" and element.find_parent("li"):
            continue

        # Capture the Lanark-specific closure note, which is
        # published as a paragraph rather than a list item.
        if (
            element.name == "p"
            and "lanark schools will close" in text.lower()
            and DATE_PATTERN.search(text)
        ):
            records.append({
                "SOURCE_ID": SOURCE_ID,
                "ACADEMIC_YEAR": academic_year,
                "AUTHORITY": AUTHORITY,
                "EVENT_NAME": "Lanark Schools - Local Holiday Closure",
                "RAW_DATE_TEXT": text.lstrip("* ").strip(),
                "DATE_SCRAPED": date_scraped
            })

            continue

        if element.name != "li":
            continue

        # Avoid nested list duplication.
        if element.find_parent("li"):
            continue

        if not DATE_PATTERN.search(text):
            continue

        if not current_month:
            continue

        event_label = classify_event(text)

        records.append({
            "SOURCE_ID": SOURCE_ID,
            "ACADEMIC_YEAR": academic_year,
            "AUTHORITY": AUTHORITY,
            "EVENT_NAME": f"{current_month} - {event_label}",
            "RAW_DATE_TEXT": text,
            "DATE_SCRAPED": date_scraped
        })

    return records


# --------------------------------------------- Scraper ---------------------------------------------

def scrape_south_lanarkshire():

    start_url = get_source_url(SOURCE_ID)

    session = requests.Session()

    year_pages = discover_year_pages(
        session,
        start_url
    )

    if not year_pages:
        raise ValueError(
            "No academic-year pages were discovered. "
            "Check the school holiday page and its previous/next links."
        )

    records = []

    for academic_year, page_url in sorted(year_pages.items()):

        response = session.get(
            page_url,
            headers=HEADERS,
            timeout=TIMEOUT
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        page_records = extract_month_events(
            soup,
            academic_year
        )

        records.extend(page_records)

    if not records:
        raise ValueError(
            "No school holiday records were extracted. "
            "Check the month headings and list-item structure."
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
