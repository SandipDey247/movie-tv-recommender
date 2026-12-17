from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "tv_shows_base.csv"
OUTPUT_FILE = PROCESSED_DIR / "tv_shows_with_crew.csv"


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
    tv_shows = pd.read_csv(INPUT_FILE, keep_default_na=False, na_values=[""])
    crew = load_file(
        filename="title.crew.tsv.gz",
        columns=["tconst", "directors", "writers"],
        dtypes=str,
    )
    crew = crew.rename(columns={"tconst": "imdb_id"})

    tv_shows = tv_shows.merge(crew, how="left", on="imdb_id")

    print(tv_shows.shape)
    print(tv_shows.isna().sum())
    print(tv_shows.duplicated(subset=["imdb_id"]).sum())

    tv_shows.to_csv(OUTPUT_FILE, index=False)

    print(f"Successfully loaded {len(tv_shows)} shows.")


if __name__ == "__main__":
    main()
