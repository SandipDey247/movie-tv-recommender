import os
import pathlib
import unicodedata

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("display.width", 200)

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
INPUT_FILE = PROCESSED_DIR / "imdb_tmdb_combined_features.csv"
PERSONS_FILE = PROCESSED_DIR / "persons.csv"
ALTERNATIVE_TITLES_FILE = PROCESSED_DIR / "movies_search_titles.csv"

load_dotenv()

required = {
    "username": os.getenv("MYSQL_USER"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": os.getenv("MYSQL_DB"),
}

missing = [key for key, value in required.items() if not value]

if missing:
    raise ValueError(f"{', '.join(missing)} values missing")

url = URL.create(
    "mysql+pymysql",
    username=required["username"],
    password=required["password"],
    host=os.getenv("MYSQL_HOST", "localhost"),
    port=int(os.getenv("MYSQL_PORT", "3306")),
    database=required["database"],
    query={"charset": "utf8mb4"},
)

engine = create_engine(url)

movies = pd.read_csv(INPUT_FILE)
persons = pd.read_csv(PERSONS_FILE)
alternative_titles = pd.read_csv(ALTERNATIVE_TITLES_FILE, keep_default_na=False)

print(movies.shape)
print(movies.columns)

print(persons.shape)
print(persons.columns)

print(alternative_titles.shape)
print(alternative_titles.columns)

COLLECTION_COLUMNS = ["collection_id", "collection_name"]
PERSON_COLUMNS = ["person_id", "person_name"]
MOVIE_COLUMNS = [
    "imdb_id",
    "tmdb_id",
    "primary_title",
    "original_title",
    "release_year",
    "runtime_mins",
    "imdb_rating",
    "imdb_votes",
    "original_language",
    "overview",
    "poster_path",
    "backdrop_path",
    "budget",
    "revenue",
    "tagline",
    "popularity",
    "collection_id",
]

TITLES_COLUMN = ["imdb_id", "alternative_title"]


def prepare_lookup_table(movie, column, separator, output_column, regex=False):
    df = (
        movie[column]
        .str.split(separator, regex=regex)
        .explode()
        .str.strip()
        .dropna()
        .drop_duplicates()
    )
    return df.to_frame(name=output_column)


def prepare_junction_table(movie, column, separator, rename_column=None, regex=False):
    df = movie[["imdb_id", column]].copy()
    df[column] = df[column].str.split(separator, regex=regex)
    df = df.explode(column)
    df[column] = df[column].str.strip()
    df = df.dropna().drop_duplicates()
    if rename_column:
        df = df.rename(columns={column: rename_column})
    return df


def clean_roles(movie, column, role_name):
    df = prepare_junction_table(movie, column, separator=",", rename_column="person_id")
    df["role"] = role_name
    df["cast_order"] = pd.NA
    return df


def prepare_movie_persons(movie):
    directors_clean = clean_roles(movie, column="directors", role_name="director")
    writers_clean = clean_roles(movie, column="writers", role_name="writer")
    actors_clean = clean_roles(movie, column="top_cast_ids", role_name="actor")
    actors_clean["cast_order"] = actors_clean.groupby("imdb_id").cumcount() + 1
    df = pd.concat([directors_clean, writers_clean, actors_clean], ignore_index=True)
    df["cast_order"] = df["cast_order"].astype("Int64")
    return df


def prepare_collection(movie):
    df = movie[COLLECTION_COLUMNS].dropna().drop_duplicates()
    df["collection_id"] = df["collection_id"].astype(int)
    return df


def prepare_persons(person):
    df = person[PERSON_COLUMNS]
    return df


def prepare_movies(movie):
    df = movie[MOVIE_COLUMNS].copy()
    float_list = ["tmdb_id", "runtime_mins", "budget", "revenue", "collection_id"]
    for float_item in float_list:
        df[float_item] = df[float_item].astype("Int64")
    return df


def prepare_alternative_titles(title):
    df = title[TITLES_COLUMN]
    return df


def check_accent(word):
    normalized = unicodedata.normalize("NFKD", word.lower())
    result = ""

    for char in normalized:
        if unicodedata.combining(char) == 0:
            result += char

    return result


genres_df = prepare_lookup_table(
    movie=movies, column="genres", separator=",", output_column="genre_name"
)

keywords_df = prepare_lookup_table(
    movie=movies, column="keywords_name", separator="|", output_column="keyword_name"
)

countries_df = prepare_lookup_table(
    movie=movies, column="origin_country", separator="|", output_column="country_code"
)

production_companies_df = prepare_lookup_table(
    movie=movies,
    column="production_companies",
    separator="|",
    output_column="company_name",
)

movie_genres_df = prepare_junction_table(movie=movies, column="genres", separator=",")

movie_keywords_df = prepare_junction_table(
    movie=movies, column="keywords_name", separator="|"
)

movie_countries_df = prepare_junction_table(
    movie=movies, column="origin_country", separator="|", rename_column="country_code"
)

movie_companies_df = prepare_junction_table(
    movie=movies,
    column="production_companies",
    separator="|",
    rename_column="company_name",
)

movie_person_df = prepare_movie_persons(movie=movies)

collection_df = prepare_collection(movie=movies)

persons_df = prepare_persons(person=persons)

movies_df = prepare_movies(movie=movies)

alternative_titles_df = prepare_alternative_titles(title=alternative_titles)

TABLE_LIST = {
    "collection": collection_df,
    "genres": genres_df,
    "keywords": keywords_df,
    "countries": countries_df,
    "production_companies": production_companies_df,
    "persons": persons_df,
    "movies": movies_df,
    "movie_genres": movie_genres_df,
    "movie_person": movie_person_df,
    "movie_keywords": movie_keywords_df,
    "movie_countries": movie_countries_df,
    "movie_companies": movie_companies_df,
    "movie_alternative_titles": alternative_titles_df,
}

EMPTY_STRING_COLUMNS = {
    "genres": ["genre_name"],
    "keywords": ["keyword_name"],
    "countries": ["country_code"],
    "production_companies": ["company_name"],
    "persons": ["person_name"],
    "movie_genres": ["genres"],
    "movie_keywords": ["keywords_name"],
    "movie_countries": ["country_code"],
    "movie_companies": ["company_name"],
    "movie_alternative_titles": ["alternative_title", "imdb_id"],
}

MAX_STRING_LENGTH_COLUMNS = {
    "collection": ["collection_name"],
    "genres": ["genre_name"],
    "keywords": ["keyword_name"],
    "countries": ["country_code"],
    "production_companies": ["company_name"],
    "persons": ["person_name", "person_id"],
    "movies": [
        "imdb_id",
        "primary_title",
        "original_title",
        "original_language",
        "poster_path",
        "backdrop_path",
    ],
    "movie_countries": ["country_code"],
    "movie_companies": ["company_name"],
    "movie_alternative_titles": ["alternative_title", "imdb_id"],
}

MIN_STRING_LENGTH_COLUMNS = {
    "countries": ["country_code"],
    "movie_countries": ["country_code"],
    "movie_companies": ["company_name"],
}

CASE_ACCENT_COLUMNS = {
    "genres": ["genre_name"],
    "keywords": ["keyword_name"],
    "countries": ["country_code"],
    "production_companies": ["company_name"],
    "persons": ["person_id"],
    "movies": ["imdb_id"],
}


def verify_dataframe(df, table_name):
    print(f"Verifying table: {table_name}")
    print(f"{table_name} shape is: {df.shape}.")
    print(f"First 10 values of {table_name} are:\n {df.head(10)}.")
    print(f"{table_name} dtypes:\n {df.dtypes}")
    print(f"{table_name} null values: {df.isna().sum()}")
    print(f"{table_name} duplicated values: {df.duplicated().sum()}")


def verify_empty_string(df, table_name, columns):
    for column in columns:
        empty_count = (df[column] == "").sum()
        print(f"{table_name} empty string values in {column}: {empty_count}.")


def verify_max_string_length(df, table_name, columns):
    for column in columns:
        max_length = df[column].str.len().max()
        print(f"{table_name} max length of {column} is {max_length}.")


def verify_min_string_length(df, table_name, columns):
    for column in columns:
        min_length = df[column].str.len().min()
        print(f"{table_name} min length of {column} is {min_length}.")


def verify_case_accent(df, table_name, columns):
    for column in columns:
        original_count = df[column].nunique()

        case_count = df[column].str.lower().nunique()

        accent_count = df[column].apply(check_accent).nunique()

        if original_count != case_count:
            print(f"{table_name}: {column} has case-related collisions")

        if case_count != accent_count:
            print(f"{table_name}: {column} has accent-related collisions")


for table, dataframe in TABLE_LIST.items():
    verify_dataframe(dataframe, table)

    empty_string_column = EMPTY_STRING_COLUMNS.get(table)
    max_string_columns = MAX_STRING_LENGTH_COLUMNS.get(table)
    min_string_columns = MIN_STRING_LENGTH_COLUMNS.get(table)
    case_accent_string_columns = CASE_ACCENT_COLUMNS.get(table)

    if empty_string_column is not None:
        verify_empty_string(dataframe, table, empty_string_column)

    if max_string_columns is not None:
        verify_max_string_length(dataframe, table, max_string_columns)

    if min_string_columns is not None:
        verify_min_string_length(dataframe, table, min_string_columns)

    if case_accent_string_columns is not None:
        verify_case_accent(dataframe, table, case_accent_string_columns)


def insert_table(df_name, table_name, chunksize=None):
    with engine.begin() as conn:
        count_query = f"select count(*) from {table_name};"
        before_count = conn.execute(text(count_query)).scalar()
        print(f"{table_name} row count before insert is: {before_count}")
        if before_count == 0:
            df_name.to_sql(
                name=table_name,
                con=conn,
                if_exists="append",
                index=False,
                chunksize=chunksize,
            )
            after_count = conn.execute(text(count_query)).scalar()
            if after_count == len(df_name):
                print(f"{table_name} row count after insert is: {after_count}")
            else:
                raise ValueError("Row count not matched")
        else:
            print(f"Skipped {table_name}: already contains {before_count} rows.")


def verify_foreign_keys(child_df, child_column, parent_table, parent_column):
    with engine.begin() as conn:
        parent_db = pd.read_sql(f"select {parent_column} from {parent_table};", conn)
        parent_db_set = set(parent_db[parent_column])
        missing_set = set(child_df[child_column].dropna()) - parent_db_set
        print(f"Missing {child_column}: {len(missing_set)}")
        return missing_set


def map_lookup_ids(child_df, child_column, parent_table, parent_column, id_column):
    with engine.begin() as conn:
        parent_db = pd.read_sql(
            f"select {parent_column}, {id_column} from {parent_table};", conn
        )
        child_df = child_df.merge(
            parent_db, left_on=child_column, right_on=parent_column, how="left"
        )
        missing_count = child_df[id_column].isna().sum()
        if missing_count == 0:
            print(f"Missing values in {id_column} are {missing_count}.")
        else:
            raise ValueError(f"{missing_count} missing IDs in {id_column}")
        return child_df


DIRECT_LOAD_TABLES = {
    "collections": collection_df,
    "genres": genres_df,
    "keywords": keywords_df,
    "countries": countries_df,
    "production_companies": production_companies_df,
    "persons": persons_df,
}

for table, df in DIRECT_LOAD_TABLES.items():
    if table == "persons":
        insert_table(df_name=df, table_name=table, chunksize=5000)
    else:
        insert_table(df_name=df, table_name=table)

collection_missing_set = verify_foreign_keys(
    child_df=movies_df,
    child_column="collection_id",
    parent_table="collections",
    parent_column="collection_id",
)
if not collection_missing_set:
    insert_table(df_name=movies_df, table_name="movies", chunksize=5000)
else:
    raise ValueError("There is one or more missing values")

missing_movie_ids_set = verify_foreign_keys(
    child_df=movie_person_df,
    child_column="imdb_id",
    parent_table="movies",
    parent_column="imdb_id",
)

missing_person_ids_set = verify_foreign_keys(
    child_df=movie_person_df,
    child_column="person_id",
    parent_table="persons",
    parent_column="person_id",
)

if missing_movie_ids_set:
    raise ValueError(
        "movie_person_df contains IDs that do not exist in the movies table."
    )
missing_person_mask = movie_person_df["person_id"].isin(missing_person_ids_set)
final_movie_person_df = movie_person_df[~missing_person_mask]
print(f"Rows removed: {missing_person_mask.sum()}")
insert_table(df_name=final_movie_person_df, table_name="movie_persons", chunksize=5000)

missing_country_ids_set = verify_foreign_keys(
    child_df=movie_countries_df,
    child_column="country_code",
    parent_table="countries",
    parent_column="country_code",
)

missing_movies_ids_set = verify_foreign_keys(
    child_df=movie_countries_df,
    child_column="imdb_id",
    parent_table="movies",
    parent_column="imdb_id",
)

if missing_country_ids_set or missing_movies_ids_set:
    raise ValueError(
        "movie_countries_df contains IDs that do not exist in the movies or countries tables."
    )

insert_table(
    df_name=movie_countries_df,
    table_name="movie_countries",
    chunksize=5000,
)

mapped_movie_genres_df = map_lookup_ids(
    child_df=movie_genres_df,
    child_column="genres",
    parent_table="genres",
    parent_column="genre_name",
    id_column="genre_id",
)
final_movie_genres_df = mapped_movie_genres_df[["imdb_id", "genre_id"]]

print(final_movie_genres_df.duplicated(subset=["imdb_id", "genre_id"]).sum())

missing_movie_ids = verify_foreign_keys(
    child_df=final_movie_genres_df,
    child_column="imdb_id",
    parent_table="movies",
    parent_column="imdb_id",
)
if missing_movie_ids:
    raise ValueError("movie_genres contains missing IMDb IDs.")
insert_table(
    df_name=final_movie_genres_df,
    table_name="movie_genres",
    chunksize=5000,
)

mapped_movie_keywords_df = map_lookup_ids(
    child_df=movie_keywords_df,
    child_column="keywords_name",
    parent_table="keywords",
    parent_column="keyword_name",
    id_column="keyword_id",
)
final_movie_keywords_df = mapped_movie_keywords_df[["imdb_id", "keyword_id"]]
missing_movie_ids = verify_foreign_keys(
    child_df=final_movie_keywords_df,
    child_column="imdb_id",
    parent_table="movies",
    parent_column="imdb_id",
)
if missing_movie_ids:
    raise ValueError("movie_keywords contains missing IMDb IDs.")
insert_table(
    df_name=final_movie_keywords_df,
    table_name="movie_keywords",
    chunksize=5000,
)

mapped_movie_companies_df = map_lookup_ids(
    child_df=movie_companies_df,
    child_column="company_name",
    parent_table="production_companies",
    parent_column="company_name",
    id_column="company_id",
)
final_movie_companies_df = mapped_movie_companies_df[["imdb_id", "company_id"]]
missing_movie_ids = verify_foreign_keys(
    child_df=final_movie_companies_df,
    child_column="imdb_id",
    parent_table="movies",
    parent_column="imdb_id",
)
if missing_movie_ids:
    raise ValueError("movie_companies contains missing IMDb IDs.")
insert_table(
    df_name=final_movie_companies_df,
    table_name="movie_companies",
    chunksize=5000,
)

alternative_titles_missing_set = verify_foreign_keys(
    child_df=alternative_titles_df,
    child_column="imdb_id",
    parent_table="movies",
    parent_column="imdb_id",
)

if not alternative_titles_missing_set:
    insert_table(
        df_name=alternative_titles_df,
        table_name="movie_alternative_titles",
        chunksize=5000,
    )
else:
    raise ValueError("alternative_titles contains missing IMDb IDs.")
