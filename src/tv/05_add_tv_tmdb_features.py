import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

import pandas as pd
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from requests.exceptions import HTTPError


ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
INPUT_FILE = PROCESSED_DIR / "tv_shows_with_person_names.csv"
OUTPUT_FILE = PROCESSED_DIR / "tv_tmdb_info.csv"

BATCH_SIZE = 500
MIN_VOTE = 1000
WORKERS = 10

tv_shows = pd.read_csv(INPUT_FILE, keep_default_na=False, na_values=[""])
FIND_URL = "https://api.themoviedb.org/3/find/"
TV_URL = "https://api.themoviedb.org/3/tv/"
COLUMNS = [
    "imdb_id",
    "tmdb_id",
    "original_language",
    "overview",
    "poster_path",
    "backdrop_path",
    "origin_country",
    "production_companies",
    "tagline",
    "popularity",
    "keywords_name",
    "creator_names",
    "number_of_seasons",
    "number_of_episodes",
    "status",
    "networks",
]


load_dotenv()

# token = os.getenv("TMDB_ACCESS_TOKEN")
api_key = os.getenv("TMDB_API_KEY")

thread_local = threading.local()


def create_session(api_key):
    session = requests.Session()
    session.params.update({"api_key": api_key})
    session.mount(
        "https://",
        HTTPAdapter(
            max_retries=Retry(
                total=5,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
            )
        ),
    )
    return session


def get_session():
    if not hasattr(thread_local, "session"):
        thread_local.session = create_session(api_key)
    return thread_local.session


def get_tmdb_id(imdb_id):
    imdb_id = imdb_id.strip()
    if not imdb_id.startswith("tt"):
        raise ValueError(f"Not a valid IMDb id: {imdb_id}")

    response = get_session().get(
        f"{FIND_URL}{imdb_id}",
        params={"external_source": "imdb_id"},
        timeout=10,
    )
    response.raise_for_status()
    data = response.json()
    tv_results = data.get("tv_results", [])
    if len(tv_results) == 1:
        result = tv_results[0]["id"]
    else:
        result = None
    return result


# print(get_tmdb_id("tt0944947"))
# print(get_tmdb_id("tt0903747"))
# print(get_tmdb_id("tt0386676"))


def fetch_tv(imdb_id):
    session = get_session()
    tmdb_id = get_tmdb_id(imdb_id)
    if tmdb_id is None:
        return None
    response = session.get(
        url=f"{TV_URL}{tmdb_id}", params={"append_to_response": "keywords"}, timeout=10
    )
    response.raise_for_status()
    data = response.json()
    kw_name = []

    keywords = data.get("keywords", {}).get("results", [])

    for row in keywords:
        keywords_name = row.get("name")
        if keywords_name:
            kw_name.append(keywords_name)

    origin_countries = data.get("origin_country", [])

    prod_name = []

    production = data.get("production_companies", [])

    for row in production:
        name = row.get("name")
        if name:
            prod_name.append(name)

    creator = []

    created_by = data.get("created_by", [])
    for row in created_by:
        name = row.get("name")
        if name:
            creator.append(name)

    channel = data.get("networks", [])

    networks = []

    for row in channel:
        name = row.get("name")
        if name:
            networks.append(name)

    tv_info = {
        "imdb_id": imdb_id,
        "tmdb_id": data.get("id"),
        "keywords_name": " | ".join(kw_name),
        "origin_country": " | ".join(origin_countries),
        "production_companies": " | ".join(prod_name),
        "original_language": data.get("original_language"),
        "overview": data.get("overview"),
        "poster_path": data.get("poster_path"),
        "tagline": data.get("tagline"),
        "popularity": data.get("popularity"),
        "backdrop_path": data.get("backdrop_path"),
        "creator_names": " | ".join(creator),
        "number_of_seasons": data.get("number_of_seasons"),
        "number_of_episodes": data.get("number_of_episodes"),
        "status": data.get("status"),
        "networks": " | ".join(networks),
    }
    return tv_info


# result = fetch_tv("tt0903747")
#
# print(result)
# print(len(result))
# print(set(COLUMNS) - set(result))
# print(set(result) - set(COLUMNS))
#
def get_completed_ids():
    if OUTPUT_FILE.exists():
        df = pd.read_csv(OUTPUT_FILE, usecols=["imdb_id"])
        films = set(df["imdb_id"])
        return films
    else:
        return set()


#


def save_batch(film_list):
    df = pd.DataFrame(film_list, columns=COLUMNS)

    if OUTPUT_FILE.exists():
        df.to_csv(OUTPUT_FILE, mode="a", header=False, index=False)
    else:
        df.to_csv(OUTPUT_FILE, mode="w", header=True, index=False)


def save_failed_ids(id):
    if (PROCESSED_DIR / "failed_tv.csv").exists():
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "failed_tv.csv", mode="a", header=False, index=False
        )
    else:
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "failed_tv.csv", mode="a", header=True, index=False
        )


def save_not_found_ids(id):
    if (PROCESSED_DIR / "not_found_tv.csv").exists():
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "not_found_tv.csv", mode="a", header=False, index=False
        )
    else:
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "not_found_tv.csv", mode="a", header=True, index=False
        )


def main():
    priority_shows = tv_shows[tv_shows["imdb_votes"] >= MIN_VOTE]
    tv_show_list = priority_shows["imdb_id"].to_list()
    all_shows = []
    not_found = []
    failed_shows = []
    success_count = 0
    complete_ids = get_completed_ids()
    pending_shows = [film_id for film_id in tv_show_list if film_id not in complete_ids]
    print(f"Pending shows: {len(pending_shows):,}")

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = {}

        for show in pending_shows:
            future = executor.submit(fetch_tv, show)
            futures[future] = show

        for i, future in enumerate(as_completed(futures), start=1):
            show = futures[future]
            try:
                tv_show_data = future.result()
                if tv_show_data is None:
                    not_found.append(show)
                    save_not_found_ids(show)
                    continue
                all_shows.append(tv_show_data)
                success_count += 1
                complete_ids.add(show)

                print(
                    f"Processed: {i}/ {len(pending_shows)} processed | Batch saved {len(all_shows)} |{len(complete_ids)} total shows completed."
                )

                if len(all_shows) >= BATCH_SIZE:
                    save_batch(all_shows)

                    all_shows.clear()

                # print(movie_data)
            except HTTPError as e:
                if e.response.status_code == 404:
                    not_found.append(show)
                    save_not_found_ids(show)

                elif e.response.status_code in [401, 403]:
                    raise
                else:
                    failed_shows.append(show)
                    save_failed_ids(show)

            except (
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
                requests.exceptions.RetryError,
            ):
                failed_shows.append(show)
                save_failed_ids(show)

        if all_shows:
            save_batch(all_shows)

        print(f"{success_count} shows loaded successfully.")

    if OUTPUT_FILE.exists():
        df = pd.read_csv(OUTPUT_FILE)

        print(df.shape)
        print(df["imdb_id"].duplicated().sum())
        print(df["imdb_id"].isna().sum())

    print(f"Not found: {len(not_found)}")
    print(f"Failed: {len(failed_shows)}")


if __name__ == "__main__":
    main()

# print(data.keys())
# for key, value in movie_info.items():
#     print(key, ":", value)
