
# -------------------------------------------- Overview --------------------------------------------

# Coordinate the execution of individual authority scrapers and combine their outputs into a single
# DataFrame, while retaining a record of successful and failed scraper runs.



# --------------------------------------------- Imports --------------------------------------------

import pandas as pd

from scrapers.authorities.src001_aberdeenshire                  import scrape_aberdeenshire
from scrapers.authorities.src002_bath_north_east_somerset       import scrape_bath_north_east_somerset
from scrapers.authorities.src003_central_bedfordshire           import scrape_central_bedfordshire
from scrapers.authorities.src004_birmingham                     import scrape_birmingham
from scrapers.authorities.src005_bournemouth_christchurch_poole import scrape_bournemouth_christchurch_poole
from scrapers.authorities.src006_bradford                       import scrape_bradford
from scrapers.authorities.src007_bristol                        import scrape_bristol
from scrapers.authorities.src008_buckinghamshire                import scrape_buckinghamshire
from scrapers.authorities.src009_cambridgeshire                 import scrape_cambridgeshire
from scrapers.authorities.src010_cardiff                        import scrape_cardiff
from scrapers.authorities.src011_cheshire_west_and_chester      import scrape_cheshire_west_and_chester
from scrapers.authorities.src012_cornwall                       import scrape_cornwall
from scrapers.authorities.src017_devon                          import scrape_devon
from scrapers.authorities.src020_dudley                         import scrape_dudley
from scrapers.authorities.src021_dundee                         import scrape_dundee
from scrapers.authorities.src027_edinburgh                      import scrape_edinburgh
from scrapers.authorities.src030_falkirk                        import scrape_falkirk
from scrapers.authorities.src041_kirklees                       import scrape_kirklees
from scrapers.authorities.src042_knowsley                       import scrape_knowsley
from scrapers.authorities.src043_lancashire                     import scrape_lancashire
from scrapers.authorities.src044_leeds                          import scrape_leeds
from scrapers.authorities.src046_lincolnshire                   import scrape_lincolnshire
from scrapers.authorities.src047_liverpool                      import scrape_liverpool
from scrapers.authorities.src053_north_lanarkshire              import scrape_north_lanarkshire
from scrapers.authorities.src054_north_northamptonshire         import scrape_north_northamptonshire
from scrapers.authorities.src058_northern_ireland               import scrape_northern_ireland
from scrapers.authorities.src064_redbridge                      import scrape_redbridge
from scrapers.authorities.src065_renfrewshire                   import scrape_renfrewshire
from scrapers.authorities.src066_rhondda_cynon_taf              import scrape_rhondda_cynon_taf
from scrapers.authorities.src067_rotherham                      import scrape_rotherham
from scrapers.authorities.src068_salford                        import scrape_salford
from scrapers.authorities.src069_sandwell                       import scrape_sandwell
from scrapers.authorities.src070_scottish_borders               import scrape_scottish_borders
from scrapers.authorities.src209_wales                          import scrape_wales
from scrapers.source_config                                     import SourceBlockedError, SourceNoDataError, get_source_url



# --------------------------------------------- Input ----------------------------------------------

# Register the available authority scrapers using their SOURCE_ID as the key.
SCRAPERS = {"SRC001": scrape_aberdeenshire
           ,"SRC002": scrape_bath_north_east_somerset
           ,"SRC003": scrape_central_bedfordshire
           ,"SRC004": scrape_birmingham
           ,"SRC005": scrape_bournemouth_christchurch_poole
           ,"SRC006": scrape_bradford
           ,"SRC007": scrape_bristol
           ,"SRC008": scrape_buckinghamshire
           ,"SRC009": scrape_cambridgeshire
           ,"SRC010": scrape_cardiff
           ,"SRC011": scrape_cheshire_west_and_chester
           ,"SRC012": scrape_cornwall
           ,"SRC017": scrape_devon
           ,"SRC020": scrape_dudley
           ,"SRC021": scrape_dundee
           ,"SRC027": scrape_edinburgh
           ,"SRC030": scrape_falkirk
           ,"SRC041": scrape_kirklees
           ,"SRC042": scrape_knowsley
           ,"SRC043": scrape_lancashire
           ,"SRC044": scrape_leeds
           ,"SRC046": scrape_lincolnshire
           ,"SRC047": scrape_liverpool
           ,"SRC053": scrape_north_lanarkshire
           ,"SRC054": scrape_north_northamptonshire
           ,"SRC058": scrape_northern_ireland
           ,"SRC064": scrape_redbridge
           ,"SRC065": scrape_renfrewshire
           ,"SRC066": scrape_rhondda_cynon_taf
           ,"SRC067": scrape_rotherham
           ,"SRC068": scrape_salford
           ,"SRC069": scrape_sandwell
           ,"SRC070": scrape_scottish_borders
           ,"SRC209": scrape_wales}

# Define the columns returned by the authority scrapers.
OUTPUT_COLUMNS = ["SOURCE_ID"
                 ,"ACADEMIC_YEAR"
                 ,"AUTHORITY"
                 ,"EVENT_NAME"
                 ,"RAW_DATE_TEXT"
                 ,"DATE_SCRAPED"]



# ------------------------------------------- Main Code --------------------------------------------

# Execute the selected authority scrapers and combine their outputs into a single DataFrame.
def run_scrapers(source_ids = None):

    """
    Run the registered authority scrapers and combine their outputs.

    Parameters
    ----------
    source_ids : list, optional
        SOURCE_ID values identifying the scrapers to execute. If omitted, all registered scrapers
        are executed.

    Returns
    -------
    tuple
        A combined DataFrame and a summary DataFrame containing the outcome of each scraper,
        broken down by academic year.
    """

    # Default to running all registered scrapers when no source IDs are supplied.
    if source_ids is None:
        source_ids = list(SCRAPERS.keys())

    records = []
    results = []

    # Execute each selected scraper independently so one failure does not stop the remaining runs.
    for source_id in source_ids:

        if source_id not in SCRAPERS:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "NOT REGISTERED",
                "RECORDS": 0,
                "ERROR": "No scraper registered for this SOURCE_ID"
            })
            continue

        try:
            get_source_url(source_id)
            data = SCRAPERS[source_id]()

            # Retain the returned data, including empty DataFrames.
            records.append(data)

            # Create one summary row for each academic year returned by the scraper.
            if not data.empty and "ACADEMIC_YEAR" in data.columns:

                year_summary = (
                    data.groupby("ACADEMIC_YEAR", dropna=False)
                        .size()
                        .reset_index(name="RECORDS")
                )

                for _, row in year_summary.iterrows():
                    results.append({
                        "SOURCE_ID": source_id,
                        "ACADEMIC_YEAR": row["ACADEMIC_YEAR"],
                        "STATUS": "SUCCESS",
                        "RECORDS": int(row["RECORDS"]),
                        "ERROR": None
                    })

            else:
                results.append({
                    "SOURCE_ID": source_id,
                    "ACADEMIC_YEAR": None,
                    "STATUS": "NO_DATA",
                    "RECORDS": 0,
                    "ERROR": "Scraper returned no records"
                })

        except SourceBlockedError as error:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "BLOCKED",
                "RECORDS": 0,
                "ERROR": str(error)
            })

        except SourceNoDataError as error:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "NO_DATA",
                "RECORDS": 0,
                "ERROR": str(error)
            })

        except Exception as error:
            results.append({
                "SOURCE_ID": source_id,
                "ACADEMIC_YEAR": None,
                "STATUS": "FAILED",
                "RECORDS": 0,
                "ERROR": str(error)
            })

    # Combine successful scraper outputs into a single DataFrame.
    if records:
        combined = pd.concat(records, ignore_index=True)
    else:
        combined = pd.DataFrame(columns=OUTPUT_COLUMNS)

    # Build the academic-year summary.
    summary = pd.DataFrame.from_records(results)

    # Sort by SOURCE_ID and academic year.
    if not summary.empty:
        summary = summary.sort_values(
            ["SOURCE_ID", "ACADEMIC_YEAR"],
            na_position="last"
        ).reset_index(drop=True)

    return combined, summary