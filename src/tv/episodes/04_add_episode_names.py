import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "episodes_with_cast.csv"
PERSONS_FILE = PROCESSED_DIR / "episodes_persons.csv"

PERSONS_COLUMNS = ["directors", "writers", "top_cast_ids"]

CHUNK_SIZE = 500000

pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("display.width", 200)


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


def parse_ids(value, sep=","):
    if pd.isna(value) or value == "":
        return []

    return value.split(sep)


def main():
    episodes = pd.read_csv(INPUT_FILE, keep_default_na=False, na_values=[""])

    person_ids = set()

    for column in PERSONS_COLUMNS:
        for value in episodes[column]:
            person_ids.update(parse_ids(value))

    with load_file(
        filename="name.basics.tsv.gz",
        columns=["nconst", "primaryName"],
        dtypes=str,
        chunk=CHUNK_SIZE,
    ) as reader:
        name_chunks = []
        for chunk_number, chunk in enumerate(reader, start=1):
            chunk = chunk[chunk["nconst"].isin(person_ids)]

            if not chunk.empty:
                name_chunks.append(chunk)

            print(f"Chunk {chunk_number}: {len(chunk)} matching records")

        if not name_chunks:
            raise SystemExit("No matching person ids found")

    names = pd.concat(name_chunks, ignore_index=True)

    names["primaryName"] = names["primaryName"].fillna("")

    persons = names.rename(
        columns={
            "nconst": "person_id",
            "primaryName": "person_name",
        }
    )

    print(f"Empty Names: {names['primaryName'].eq('').sum()}.")
    print(f"Missing person IDs: {person_ids - set(persons['person_id'])}")
    print(f"Name records found: {len(names):,}")
    print(f"Duplicate person IDs: {names['nconst'].duplicated().sum()}")

    # print(
    # 	tv_shows.loc[tv_shows["imdb_id"] == "tt0108778", "top_cast_names"].to_string(
    # 		index=False
    # 	)
    # )

    persons.to_csv(PERSONS_FILE, index=False)

    print(f"Saved {len(persons):,} Persons to {PERSONS_FILE}")


if __name__ == "__main__":
    main()
