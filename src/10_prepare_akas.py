from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "movies_features.csv"
OUTPUT_FILE = PROCESSED_DIR / "movies_with_alternative_titles.csv"
NEW_OUTPUT_FILE = PROCESSED_DIR / "movies_search_titles.csv"

CHUNK_SIZE = 500000


def load_file(filename, columns=None, dtypes=None, chunk=None):
    return pd.read_csv(
        RAW_DIR / filename,
        sep="\t",
        compression="gzip",
        na_values="\\N",
        keep_default_na=False,
        usecols=columns,
        dtype=dtypes,
        chunksize=chunk,
    )


def main():
    movies = pd.read_csv(INPUT_FILE, usecols=["imdb_id"])

    movie_ids = set(movies["imdb_id"])

    with load_file(
        filename=RAW_DIR / "title.akas.tsv.gz",
        columns=["titleId", "title", "region", "language", "types", "isOriginalTitle"],
        dtypes=str,
        chunk=CHUNK_SIZE,
    ) as reader:
        alternative_titles_chunk = []
        for chunk_number, chunk in enumerate(reader, start=1):
            chunk = chunk[(chunk["titleId"].isin(movie_ids))]
            if not chunk.empty:
                alternative_titles_chunk.append(chunk)
                print(f"Chunk {chunk_number}: {len(chunk):,} matching rows.")

    alternative_titles = pd.concat(alternative_titles_chunk, ignore_index=True)

    alternative_titles = alternative_titles.rename(
        columns={
            "titleId": "imdb_id",
            "title": "alternative_title",
            "types": "title_types",
            "isOriginalTitle": "is_original_title",
        }
    )

    search_titles = alternative_titles[["imdb_id", "alternative_title"]].copy()

    search_titles["alternative_title"] = search_titles["alternative_title"].str.strip()
    search_titles = search_titles.drop_duplicates()
    search_titles = search_titles.dropna()
    search_titles = search_titles[search_titles["alternative_title"] != ""]

    original_titles = alternative_titles[alternative_titles["is_original_title"] == "1"]

    known_language_titles = original_titles[original_titles["language"].notna()]

    print(f"Successfully loaded:\n {len(alternative_titles)} titles.")
    print(f"Unique movies:\n {alternative_titles['imdb_id'].nunique()}")
    print(f"Missing values:\n {alternative_titles.isnull().sum()}")
    print(
        f"Duplicated values:\n {alternative_titles.duplicated(subset=['imdb_id', 'alternative_title']).sum()}"
    )

    print(f"Total origianl movies:\n {len(original_titles)}")
    print(f"Missing values:\n {original_titles['language'].isnull().sum()}")
    print(f"Known languages:\n {original_titles['language'].notna().sum()}")
    print(f"Unique language movies:\n {known_language_titles['imdb_id'].nunique()}")

    print(f"Total search titles:\n {len(search_titles)}")
    print(
        f"Empty alternative titles:\n {(search_titles['alternative_title'] == '').sum()}"
    )
    print(f"Duplicated titles: \n {search_titles.duplicated().sum()}")
    print(f"Missing values:\n {search_titles.isna().sum()}")
    print(f"Unique movies:\n {search_titles['imdb_id'].nunique()}")
    print(
        f"Maximum string length:\n {search_titles['alternative_title'].str.len().max()}"
    )

    alternative_titles.to_csv(OUTPUT_FILE, index=False)
    search_titles.to_csv(NEW_OUTPUT_FILE, index=False)


if __name__ == "__main__":
    main()
