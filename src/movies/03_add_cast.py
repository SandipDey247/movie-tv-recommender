from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "movies_with_crew.csv"
OUTPUT_FILE = PROCESSED_DIR / "movies_with_cast.csv"

TOP_CAST_COUNT = 8
CHUNK_SIZE = 500000


def load_file(filename, columns=None, dtypes=None, chunk=None):
    return pd.read_csv(
        RAW_DIR / filename,
        sep="\t",
        compression="gzip",
        na_values="\\N",
        usecols=columns,
        dtype=dtypes,
        chunksize=chunk,
    )


def main():
    movies = pd.read_csv(INPUT_FILE)
    movie_ids = set(movies["imdb_id"])
    with load_file(
        filename="title.principals.tsv.gz",
        columns=["tconst", "ordering", "nconst", "category"],
        dtypes=str,
        chunk=CHUNK_SIZE,
    ) as reader:
        cast_chunks = []
        for chunk_number, chunk in enumerate(reader, start=1):
            chunk = chunk[
                (chunk["tconst"].isin(movie_ids))
                & (chunk["category"].isin(["actor", "actress"]))
            ]

            if not chunk.empty:
                cast_chunks.append(chunk)

            print(f"Chunk {chunk_number}: {len(chunk)} matching records")

    cast = pd.concat(cast_chunks, ignore_index=True)
    cast["ordering"] = cast["ordering"].astype(int)

    cast = cast.sort_values(by=["tconst", "ordering"])

    print("Duplicates before:", cast.duplicated(subset=["tconst", "nconst"]).sum())

    cast = cast.drop_duplicates(subset=["tconst", "nconst"], keep="first")

    print("Duplicates after:", cast.duplicated(subset=["tconst", "nconst"]).sum())

    print(cast.shape)

    top_cast = (
        cast.groupby("tconst", sort=False)["nconst"]
        .agg(lambda ids: ",".join(ids.head(TOP_CAST_COUNT)))
        .reset_index(name="top_cast_ids")
        .rename(columns={"tconst": "imdb_id"})
    )
    # print(cast.duplicated().sum())

    # cast_counts = cast.groupby("tconst").size()

    movies = movies.merge(top_cast, on="imdb_id", how="left")
    movies["top_cast_ids"] = movies["top_cast_ids"].fillna("")
    print(f"Successfully loaded {len(movies)} rows.")

    movies.to_csv(OUTPUT_FILE, index=False)


if __name__ == "__main__":
    main()
