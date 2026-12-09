from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "imdb"
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "movies_with_cast.csv"
OUTPUT_FILE = PROCESSED_DIR / "movies_with_person_names.csv"
PERSONS_FILE = PROCESSED_DIR / "persons.csv"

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


def parse_ids(value, sep=","):
    if pd.isna(value) or value == "":
        return []

    return value.split(sep)


def ids_to_names(value, lookup, sep=","):
    name_list = []
    ids = parse_ids(value)
    for item in ids:
        name = lookup.get(item, "")
        if name != "":
            name_list.append(name)

    return sep.join(name_list)


def main():
    movies = pd.read_csv(INPUT_FILE)

    professions = ["directors", "writers", "top_cast_ids"]

    person_ids = set()

    for column in professions:
        for value in movies[column].fillna(""):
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

    name_lookup = dict(zip(names["nconst"], names["primaryName"]))
    found_ids = set(names["nconst"])
    missing_ids = person_ids - found_ids

    movies["director_names"] = movies["directors"].apply(
        ids_to_names, args=(name_lookup, " | ")
    )
    movies["writer_names"] = movies["writers"].apply(
        ids_to_names, args=(name_lookup, " | ")
    )
    movies["top_cast_names"] = movies["top_cast_ids"].apply(
        ids_to_names, args=(name_lookup, " | ")
    )

    print(f"Empty Names: {names['primaryName'].eq('').sum()}.")
    print(f"Missing person IDs: {len(missing_ids):,}")
    print(f"Unique person IDs needed: {len(person_ids):,}")
    print(f"Name records found: {len(names):,}")
    print(f"Duplicate person IDs: {names['nconst'].duplicated().sum()}")

    print(f"Movies after adding names: {len(movies):,}")

    movies.to_csv(OUTPUT_FILE, index=False)
    persons.to_csv(PERSONS_FILE, index=False)

    print(f"Saved {len(movies):,} movies to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
