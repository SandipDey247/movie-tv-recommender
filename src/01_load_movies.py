from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE = PROCESSED_DIR / "movies_base.csv"

MIN_VOTES = 1000


def load_file(filename, columns=None, dtypes=None):
    return pd.read_csv(
        RAW_DIR / filename,
        sep="\t",
        compression="gzip",
        na_values="\\N",
        usecols=columns,
        dtype=dtypes,
    )


def main():
    basics = load_file(
        filename="title.basics.tsv.gz",
        columns=[
            "tconst",
            "titleType",
            "primaryTitle",
            "originalTitle",
            "startYear",
            "runtimeMinutes",
            "genres",
            "isAdult",
        ],
        dtypes=str,
    )
    ratings = load_file(
        filename="title.ratings.tsv.gz",
        columns=None,
        dtypes={
            "tconst": str,
            "averageRating": "float32",
            "numVotes": "int32",
        },
    )

    basics = basics[basics["titleType"] == "movie"]
    movies = basics.merge(ratings, on="tconst", how="inner")

    movies = movies[(movies["isAdult"] == "0") & (movies["numVotes"] >= MIN_VOTES)]

    movies = movies.rename(
        columns={
            "tconst": "imdb_id",
            "primaryTitle": "primary_title",
            "originalTitle": "original_title",
            "startYear": "release_year",
            "runtimeMinutes": "runtime_mins",
            "averageRating": "imdb_rating",
            "numVotes": "imdb_votes",
        }
    )

    movies = movies.drop(columns=["isAdult", "titleType"])

    print(movies.shape)
    print(movies.isna().sum())
    print(movies.duplicated(subset=["imdb_id"]).sum())

    movies.to_csv(OUTPUT_FILE, index=False)

    print(f"Successfully loaded {len(movies)} movies.")


if __name__ == "__main__":
    main()
