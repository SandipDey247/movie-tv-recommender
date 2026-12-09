from pathlib import Path
import re
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = PROCESSED_DIR / "imdb_tmdb_combined_features.csv"


def load_data(file_1, file_2):
    file_1 = pd.read_csv(PROCESSED_DIR / file_1)
    file_2 = pd.read_csv(PROCESSED_DIR / file_2)

    merged_df = file_1.merge(file_2, on="imdb_id", how="left")
    return merged_df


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
    df["tmdb_id"] = df["tmdb_id"].astype("Int64")
    df["collection_id"] = df["collection_id"].astype("Int64")
    df[["budget", "revenue"]] = df[["budget", "revenue"]].astype("Int64")
    df[["budget", "revenue"]] = df[["budget", "revenue"]].replace(0, pd.NA)
    return df


def validate_df(df):
    print(df.shape)
    print(df.columns)
    print(df["imdb_id"].duplicated().sum())
    print(df["imdb_id"].isna().sum())
    print(df["tmdb_id"].isna().sum())
    print(df["keywords_clean"].isna().sum())
    print(df["overview_clean"].isna().sum())


def main():
    first_file = "movies_features.csv"
    second_file = "tmdb_info.csv"

    combined_df = load_data(first_file, second_file)

    processed_df = preprocess_df(combined_df)

    validate_df(processed_df)

    processed_df.to_csv(OUTPUT_FILE, index=False)
    print("file saved successfully")

    df = pd.read_csv(OUTPUT_FILE)
    validate_df(df)


if __name__ == "__main__":
    main()
