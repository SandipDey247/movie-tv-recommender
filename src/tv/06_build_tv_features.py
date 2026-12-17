from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

IMDB_FILE = PROCESSED_DIR / "tv_shows_with_person_names.csv"
TMDB_FILE = PROCESSED_DIR / "tv_tmdb_info.csv"
OUTPUT_FILE = PROCESSED_DIR / "tv_shows_features.csv"

NAME_SEP = " | "
TOKEN_SEP = " "

INT_COLUMNS = [
    "tmdb_id",
    "release_year",
    "end_year",
    "runtime_mins",
    "imdb_votes",
    "number_of_seasons",
    "number_of_episodes",
]

pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("display.width", 200)


def df_validation(df, name, tm=False):
    print(f"{name} shape:\n {df.shape}")
    print(f"{name} duplicated imdb_id:\n {df['imdb_id'].duplicated().sum()}")

    if tm:
        print(f"{name} columns:\n {df.columns}")
        print(f"{name} missing id:\n {df.isna().sum()}")
        print(f"{name} missing %:\n {(df.isna().mean() * 100).round(2)}%")
        print(f"{name} missing tmdb:\n {df['tmdb_id'].isna().sum()}")
        print(f"{name} duplicated:\n {df['tmdb_id'].duplicated().sum()}")


def load_data(file_1, file_2):
    file_1 = pd.read_csv(
        file_1,
        keep_default_na=False,
        na_values=[""],
        dtype={col: "Int64" for col in INT_COLUMNS},
    )
    file_2 = pd.read_csv(
        file_2,
        keep_default_na=False,
        na_values=[""],
        dtype={col: "Int64" for col in INT_COLUMNS},
    )
    merged_df = file_1.merge(file_2, on="imdb_id", how="left", validate="one_to_one")
    return merged_df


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


def clean_keywords(value):
    if pd.isna(value) or value == "":
        return ""

    k_list = value.lower().split("|")
    k_list = [v.strip().replace(" ", "-") for v in k_list]
    joined = " ".join(k_list)
    cleaned_keywords_with_regex = re.sub(pattern=r"[^\w\s-]+", repl="", string=joined)
    return cleaned_keywords_with_regex


def preprocess_df(df):
    df["keywords_clean"] = df["keywords_name"].apply(clean_keywords)
    df["overview_clean"] = df["overview"].fillna("")
    df["genres_clean"] = df["genres"].apply(clean_genres)
    df["directors_clean"] = df["director_names"].apply(clean_person_names)
    df["writers_clean"] = df["writer_names"].apply(clean_person_names)
    df["actors_clean"] = df["top_cast_names"].apply(clean_person_names)
    df["creators_clean"] = df["creator_names"].apply(clean_person_names)
    return df


def main():
    merged_tv_df = load_data(IMDB_FILE, TMDB_FILE)
    print(f"Missing TMDB IDs: {merged_tv_df['tmdb_id'].isna().sum()}")
    df_validation(merged_tv_df, "COMBINED_IMDB_TMDB")
    processed_df = preprocess_df(merged_tv_df)
    df_validation(processed_df, "MERGED")
    processed_df.to_csv(OUTPUT_FILE, index=False)
    print("file saved successfully")

    df = pd.read_csv(
        OUTPUT_FILE,
        keep_default_na=False,
        na_values=[""],
        dtype={col: "Int64" for col in INT_COLUMNS},
    )

    df_validation(df, "COMBINED_IMDB_TMDB")

    print(df.loc[df["imdb_id"] == "tt0903747"])
    print(df[["number_of_seasons", "number_of_episodes"]].max())


if __name__ == "__main__":
    main()
