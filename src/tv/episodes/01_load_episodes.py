from pathlib import Path

import pandas as pd
import csv

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
INPUT_FILE = PROCESSED_DIR / "tv_shows_features.csv"
OUTPUT_FILE = PROCESSED_DIR / "episodes_base.csv"

CHUNK_SIZE = 100000

INT_COLUMNS = [
    "season_number",
    "episode_number",
    "release_year",
    "runtime_minutes",
    "imdb_votes",
]


def load_file(filename, columns=None, dtypes=None, chunk=None):
    return pd.read_csv(
        RAW_DIR / filename,
        sep="\t",
        compression="gzip",
        na_values="\\N",
        usecols=columns,
        dtype=dtypes,
        chunksize=chunk,
        keep_default_na=False,
        quoting=csv.QUOTE_NONE,
    )


def main():
    tv_shows = pd.read_csv(INPUT_FILE)
    parent_tv_series_ids = set(tv_shows["imdb_id"])

    episodes = load_file(
        filename="title.episode.tsv.gz",
        columns=[
            "tconst",
            "parentTconst",
            "seasonNumber",
            "episodeNumber",
        ],
        dtypes=str,
    )

    filtered_episodes = episodes.loc[
        episodes["parentTconst"].isin(parent_tv_series_ids),
        ["tconst", "parentTconst", "seasonNumber", "episodeNumber"],
    ].copy()
    episode_ids_set = set(filtered_episodes["tconst"])
    del episodes

    with load_file(
        filename="title.basics.tsv.gz",
        columns=[
            "tconst",
            "primaryTitle",
            "originalTitle",
            "startYear",
            "runtimeMinutes",
        ],
        dtypes=str,
        chunk=CHUNK_SIZE,
    ) as reader:
        episodes_chunk = []
        for chunk_number, chunk in enumerate(reader, start=1):
            chunk = chunk[chunk["tconst"].isin(episode_ids_set)]

            if not chunk.empty:
                episodes_chunk.append(chunk)

            print(f"Chunk {chunk_number}: {len(chunk)} matching records")

    episodes_basics = pd.concat(episodes_chunk, ignore_index=True)
    del episodes_chunk

    episodes_basics_id_set = set(episodes_basics["tconst"])

    print(filtered_episodes.shape[0])
    print(episodes_basics.shape[0])
    print(episodes_basics["tconst"].duplicated().sum())
    print(len(episode_ids_set - episodes_basics_id_set))

    ratings = load_file(
        filename="title.ratings.tsv.gz",
        columns=None,
        dtypes={
            "tconst": str,
            "averageRating": "float32",
            "numVotes": "int32",
        },
    )
    filtered_ratings = ratings.loc[
        ratings["tconst"].isin(episode_ids_set),
        ["tconst", "averageRating", "numVotes"],
    ].copy()
    ratings_ids_set = set(filtered_ratings["tconst"])
    del ratings

    print(filtered_ratings.shape[0])
    print(filtered_ratings["tconst"].duplicated().sum())
    print(len(episode_ids_set - ratings_ids_set))

    filtered_episodes = filtered_episodes.merge(
        episodes_basics, on="tconst", how="left", validate="one_to_one"
    )
    filtered_episodes = filtered_episodes.merge(
        filtered_ratings, on="tconst", how="left", validate="one_to_one"
    )
    filtered_episodes = filtered_episodes.rename(
        columns={
            "tconst": "episode_id",
            "primaryTitle": "primary_title",
            "originalTitle": "original_title",
            "startYear": "release_year",
            "runtimeMinutes": "runtime_minutes",
            "parentTconst": "tv_id",
            "seasonNumber": "season_number",
            "episodeNumber": "episode_number",
            "averageRating": "imdb_rating",
            "numVotes": "imdb_votes",
        }
    )

    for col in INT_COLUMNS:
        filtered_episodes[col] = filtered_episodes[col].astype("Int64")

    print(filtered_episodes.shape)
    print(filtered_episodes.columns)
    print(filtered_episodes.dtypes)
    print(filtered_episodes.isna().sum())
    print(filtered_episodes["episode_id"].duplicated().sum())

    filtered_episodes.to_csv(OUTPUT_FILE, index=False)
    print(
        f"Files saved successfully {OUTPUT_FILE}, with {len(filtered_episodes)} episodes."
    )


if __name__ == "__main__":
    main()
