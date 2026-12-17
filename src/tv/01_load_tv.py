from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_FILE = PROCESSED_DIR / "tv_shows_base.csv"

MIN_VOTES = 1000


def load_file(filename, columns=None, dtypes=None):
    return pd.read_csv(
        RAW_DIR / filename,
        sep="\t",
        compression="gzip",
        na_values="\\N",
        usecols=columns,
        dtype=dtypes,
        keep_default_na=False,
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
            "endYear",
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

    basics = basics[basics["titleType"].isin(["tvSeries", "tvMiniSeries"])]
    basics = basics[basics["isAdult"] == "0"]
    ratings = ratings[ratings["numVotes"] >= MIN_VOTES]
    tv_shows = basics.merge(ratings, on="tconst", how="inner")

    tv_shows = tv_shows.rename(
        columns={
            "tconst": "imdb_id",
            "primaryTitle": "primary_title",
            "originalTitle": "original_title",
            "startYear": "release_year",
            "runtimeMinutes": "runtime_mins",
            "averageRating": "imdb_rating",
            "numVotes": "imdb_votes",
            "endYear": "end_year",
            "titleType": "title_type",
        }
    )

    tv_shows = tv_shows.drop(columns=["isAdult"])

    print(tv_shows.shape)
    print(tv_shows.isna().sum())
    print(tv_shows.duplicated(subset=["imdb_id"]).sum())

    print(tv_shows["title_type"].value_counts())
    print(tv_shows["imdb_votes"].min())

    tv_shows.to_csv(OUTPUT_FILE, index=False)

    print(f"Successfully loaded {len(tv_shows)} shows.")


if __name__ == "__main__":
    main()
