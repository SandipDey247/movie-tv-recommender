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
INPUT_FILE = PROCESSED_DIR / "movies_features.csv"
OUTPUT_FILE = PROCESSED_DIR / "tmdb_info.csv"

BATCH_SIZE = 100
MIN_VOTE = 1000
WORKERS = 5

movies = pd.read_csv(INPUT_FILE)
URL = "https://api.themoviedb.org/3/movie/"

COLUMNS = [
    "imdb_id",
    "tmdb_id",
    "original_language",
    "overview",
    "poster_path",
    "backdrop_path",
    "budget",
    "revenue",
    "origin_country",
    "production_companies",
    "tagline",
    "popularity",
    "collection_id",
    "collection_name",
    "keywords_name",
]


load_dotenv()

# token = os.getenv("TMDB_ACCESS_TOKEN")
api_key = os.getenv("TMDB_API_KEY")

thread_local = threading.local()


def create_session(api_key):
    session = requests.Session()
    session.params.update({"append_to_response": "keywords", "api_key": api_key})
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


def fetch_movie(imdb_id):
    session = get_session()
    response = session.get(url=f"{URL}{imdb_id}", timeout=10)
    response.raise_for_status()
    data = response.json()

    collection = data.get("belongs_to_collection")
    if collection:
        collection_id = collection.get("id")
        collection_name = collection.get("name")
    else:
        collection_id = None
        collection_name = None

    kw_name = []

    keywords = data.get("keywords", {}).get("keywords", [])

    for row in keywords:
        keywords_name = row.get("name")
        kw_name.append(keywords_name)

    origin_countries = data.get("origin_country", [])

    prod_name = []

    production = data.get("production_companies", [])

    for row in production:
        name = row.get("name")
        prod_name.append(name)

    movie_info = {
        "imdb_id": data.get("imdb_id"),
        "tmdb_id": data.get("id"),
        "collection_id": collection_id,
        "collection_name": collection_name,
        "keywords_name": " | ".join(kw_name),
        "origin_country": " | ".join(origin_countries),
        "production_companies": " | ".join(prod_name),
        "original_language": data.get("original_language"),
        "overview": data.get("overview"),
        "poster_path": data.get("poster_path"),
        "budget": data.get("budget"),
        "revenue": data.get("revenue"),
        "tagline": data.get("tagline"),
        "popularity": data.get("popularity"),
        "backdrop_path": data.get("backdrop_path"),
    }

    return movie_info


def get_completed_ids():
    if OUTPUT_FILE.exists():
        df = pd.read_csv(OUTPUT_FILE, usecols=["imdb_id"])
        films = set(df["imdb_id"])
        return films
    else:
        return set()


def save_batch(film_list):
    df = pd.DataFrame(film_list, columns=COLUMNS)

    if OUTPUT_FILE.exists():
        df.to_csv(OUTPUT_FILE, mode="a", header=False, index=False)
    else:
        df.to_csv(OUTPUT_FILE, mode="w", header=True, index=False)


def save_failed_ids(id):
    if (PROCESSED_DIR / "failed.csv").exists():
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "failed.csv", mode="a", header=False, index=False
        )
    else:
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "failed.csv", mode="a", header=True, index=False
        )


def save_not_found_ids(id):
    if (PROCESSED_DIR / "not_found.csv").exists():
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "not_found.csv", mode="a", header=False, index=False
        )
    else:
        pd.DataFrame({"imdb_id": [id]}).to_csv(
            PROCESSED_DIR / "not_found.csv", mode="a", header=True, index=False
        )


def main():
    priority_movies = movies[movies["imdb_votes"] >= MIN_VOTE]
    movies_list = priority_movies["imdb_id"].to_list()
    all_movies = []
    not_found = []
    failed_movies = []
    success_count = 0
    complete_ids = get_completed_ids()
    pending_movies = [film_id for film_id in movies_list if film_id not in complete_ids]

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        futures = {}

        for movie in pending_movies:
            future = executor.submit(fetch_movie, movie)
            futures[future] = movie

        for i, future in enumerate(as_completed(futures), start=1):
            movie = futures[future]
            try:
                movie_data = future.result()
                all_movies.append(movie_data)
                success_count += 1
                complete_ids.add(movie)

                print(
                    f"Processed: {i}/ {len(pending_movies)} processed | Batch saved {len(all_movies)} |{len(complete_ids)} total movies completed."
                )

                if len(all_movies) >= BATCH_SIZE:
                    save_batch(all_movies)

                    all_movies.clear()

                # print(movie_data)
            except HTTPError as e:
                if e.response.status_code == 404:
                    not_found.append(movie)
                    save_not_found_ids(movie)

                elif e.response.status_code in [401, 403]:
                    raise
                else:
                    failed_movies.append(movie)
                    save_failed_ids(movie)

            except (
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
                requests.exceptions.RetryError,
            ):
                failed_movies.append(movie)
                save_failed_ids(movie)

        if all_movies:
            save_batch(all_movies)

        print(f"{success_count} movies loaded successfully.")

    if OUTPUT_FILE.exists():
        df = pd.read_csv(OUTPUT_FILE)

        print(df.shape)
        print(df["imdb_id"].duplicated().sum())
        print(df["imdb_id"].isna().sum())


if __name__ == "__main__":
    main()

# print(data.keys())
# for key, value in movie_info.items():
#     print(key, ":", value)
