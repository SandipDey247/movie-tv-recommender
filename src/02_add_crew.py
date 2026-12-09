from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "movies_base.csv"
OUTPUT_FILE = PROCESSED_DIR / "movies_with_crew.csv"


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
    movies = pd.read_csv(INPUT_FILE)
    crew = load_file(
        filename="title.crew.tsv.gz",
        columns=["tconst", "directors", "writers"],
        dtypes=str,
    )
    crew = crew.rename(columns={"tconst": "imdb_id"})

    movies = movies.merge(crew, how="left", on="imdb_id")

    print(movies.shape)
    print(movies.isna().sum())
    print(movies.duplicated(subset=["imdb_id"]).sum())

    movies.to_csv(OUTPUT_FILE, index=False)

    print(f"Successfully loaded {len(movies)} movies.")


if __name__ == "__main__":
    main()
