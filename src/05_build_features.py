from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "movies_with_person_names.csv"
OUTPUT_FILE = PROCESSED_DIR / "movies_features.csv"

NAME_SEP = " | "
TOKEN_SEP = " "


def clean_genres(value):
    if pd.isna(value) or value == "":
        return ""
    genre_list = [g for genre in value.split(",") if (g := genre.strip().lower())]

    return TOKEN_SEP.join(genre_list)


def clean_person_names(value):
    if pd.isna(value) or value == "":
        return ""
    people = [p for person in value.split(NAME_SEP) if (p := person.strip())]

    cleaned_people = []

    for person in people:
        cleaned_person = re.sub(r"[^\w\s-]+", "", person.lower())
        cleaned_person = re.sub(r"-+", "-", cleaned_person)
        cleaned_person = "-".join(cleaned_person.split()).strip("-")

        if cleaned_person:
            cleaned_people.append(cleaned_person)

    return TOKEN_SEP.join(cleaned_people)


def main():
    movies = pd.read_csv(INPUT_FILE)
    movies["genres_clean"] = movies["genres"].apply(clean_genres)
    movies["directors_clean"] = movies["director_names"].apply(clean_person_names)
    movies["writers_clean"] = movies["writer_names"].apply(clean_person_names)
    movies["actors_clean"] = movies["top_cast_names"].apply(clean_person_names)

    movies.to_csv(OUTPUT_FILE, index=False)

    print(f"Processed {len(movies):,} movies.")

    cols = ["genres_clean", "directors_clean", "writers_clean", "actors_clean"]

    print(movies[cols].head(10).to_string(index=False))
    print(movies[cols].isna().sum())
    print((movies[cols] == "").sum())

    print(movies[(movies[cols] == "").all(axis=1)])


if __name__ == "__main__":
    main()
