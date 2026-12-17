from pathlib import Path
import csv
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "episodes_base.csv"
OUTPUT_FILE = PROCESSED_DIR / "episodes_with_crew.csv"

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
        keep_default_na=False,
        chunksize=chunk,
        quoting=csv.QUOTE_NONE,
    )


def main():
    episodes = pd.read_csv(
        INPUT_FILE,
        keep_default_na=False,
        na_values=[""],
        dtype={col: "Int64" for col in INT_COLUMNS},
    )
    episodes_ids = set(episodes["episode_id"])
    with load_file(
        filename="title.crew.tsv.gz",
        columns=["tconst", "directors", "writers"],
        dtypes=str,
        chunk=CHUNK_SIZE,
    ) as reader:
        crew_chunk = []
        for chunk_number, chunk in enumerate(reader, start=1):
            chunk = chunk[chunk["tconst"].isin(episodes_ids)]

            if not chunk.empty:
                crew_chunk.append(chunk)

            print(f"Chunk {chunk_number}: {len(chunk)} matching records")

    crew = pd.concat(crew_chunk, ignore_index=True)
    crew = crew.rename(columns={"tconst": "episode_id"})

    episodes = episodes.merge(crew, how="left", on="episode_id", validate="one_to_one")

    print(episodes.shape)
    print(episodes.isna().sum())
    print(episodes.duplicated(subset=["episode_id"]).sum())

    episodes.to_csv(OUTPUT_FILE, index=False)

    print(f"Successfully loaded {len(episodes)} crew metadata.")


if __name__ == "__main__":
    main()
