import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "episodes_with_crew.csv"
OUTPUT_FILE = PROCESSED_DIR / "episodes_with_cast.csv"

TOP_CAST_COUNT = 10
CHUNK_SIZE = 500_000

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
    episodes = pd.read_csv(
        INPUT_FILE,
        keep_default_na=False,
        na_values=[""],
        dtype={col: "Int64" for col in INT_COLUMNS},
    )
    episodes_id = set(episodes["episode_id"])
    with load_file(
        filename="title.principals.tsv.gz",
        columns=["tconst", "ordering", "nconst", "category"],
        dtypes=str,
        chunk=CHUNK_SIZE,
    ) as reader:
        cast_chunks = []
        for chunk_number, chunk in enumerate(reader, start=1):
            chunk = chunk[
                (chunk["tconst"].isin(episodes_id))
                & (chunk["category"].isin(["actor", "actress"]))
            ]

            chunk = chunk.drop("category", axis=1)
            chunk["ordering"] = chunk["ordering"].astype("int32")
            chunk = chunk.sort_values(by=["tconst", "ordering"])
            chunk = chunk.drop_duplicates(subset=["tconst", "nconst"])
            chunk = chunk.groupby("tconst", sort=False).head(TOP_CAST_COUNT)

            if not chunk.empty:
                cast_chunks.append(chunk)

            print(f"Chunk {chunk_number}: {len(chunk)} matching records")

    cast = pd.concat(cast_chunks, ignore_index=True)
    del cast_chunks

    print(cast.shape)
    cast = cast.sort_values(by=["tconst", "ordering"])
    cast = cast.drop_duplicates(subset=["tconst", "nconst"], keep="first")
    top_cast = (
        cast.groupby("tconst", sort=False)["nconst"]
        .agg(lambda ids: ",".join(ids.head(TOP_CAST_COUNT)))
        .reset_index(name="top_cast_ids")
        .rename(columns={"tconst": "episode_id"})
    )
    print(cast.duplicated().sum())

    episodes = episodes.merge(
        top_cast, on="episode_id", how="left", validate="one_to_one"
    )
    episodes["top_cast_ids"] = episodes["top_cast_ids"].fillna("")
    print(episodes.shape)
    print(episodes["episode_id"].duplicated().sum())
    print((episodes["top_cast_ids"] == "").sum())

    episodes.to_csv(OUTPUT_FILE, index=False)
    print(f"Successfully loaded {len(episodes)} cast metadata.")


if __name__ == "__main__":
    main()
