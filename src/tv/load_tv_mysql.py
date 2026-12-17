import os
import pathlib
import unicodedata

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, bindparam
from sqlalchemy.engine import URL

pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("display.width", 200)

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
INPUT_FILE = PROCESSED_DIR / "tv_shows_features.csv"
PERSONS_FILE = PROCESSED_DIR / "tv_persons.csv"
# ALTERNATIVE_TITLES_FILE = PROCESSED_DIR / "movies_search_titles.csv"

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

INT_COLUMNS = [
    "tmdb_id",
    "release_year",
    "end_year",
    "runtime_mins",
    "imdb_votes",
    "number_of_seasons",
    "number_of_episodes",
]

PERSON_COLUMNS = ["person_id", "person_name"]

TV_SERIES_COLUMNS = [
    "imdb_id",
    "tmdb_id",
    "primary_title",
    "original_title",
    "title_type",
    "release_year",
    "end_year",
    "runtime_mins",
    "imdb_rating",
    "imdb_votes",
    "original_language",
    "overview",
    "number_of_seasons",
    "number_of_episodes",
    "status",
    "poster_path",
    "backdrop_path",
    "tagline",
    "popularity",
]

tv_shows = pd.read_csv(
    INPUT_FILE,
    keep_default_na=False,
    na_values=[""],
    dtype={col: "Int64" for col in INT_COLUMNS},
)
tv_persons = pd.read_csv(PERSONS_FILE, keep_default_na=False, na_values=[""])

# print(tv_shows.shape)
# print(tv_shows.dtypes)
#
# print(tv_persons.shape)
# print(tv_persons.dtypes)


def prepare_lookup_table(tv, column, separator, output_column, regex=False):
    df = (
        tv[column]
        .str.split(separator, regex=regex)
        .explode()
        .str.strip()
        .dropna()
        .drop_duplicates()
    )
    final_df = df[df != ""]
    return final_df.to_frame(name=output_column)


def filter_new_records(df, table, column):
    with engine.connect() as conn:
        query = f"select {column} from {table} "
        all_item_list = conn.execute(text(query)).scalars().all()
        already_have_mask = df[column].isin(all_item_list)
        new_item_df = df[~already_have_mask]
        print(f"{table}: {len(new_item_df)} new records")
        return new_item_df


def prepare_junction_table(tv, column, separator, rename_column=None, regex=False):
    df = tv[["imdb_id", column]].copy()
    df[column] = df[column].str.split(separator, regex=regex)
    df = df.explode(column)
    df[column] = df[column].str.strip()
    df = df.dropna().drop_duplicates()
    final_df = df[df[column] != ""]
    if rename_column:
        final_df = final_df.rename(columns={column: rename_column})
    return final_df


def prepare_persons(person):
    df = person[PERSON_COLUMNS]
    return df


def prepare_tv(tv):
    df = tv[TV_SERIES_COLUMNS].copy()
    return df


def clean_roles(tv, column, role_name):
    df = prepare_junction_table(tv, column, separator=",", rename_column="person_id")
    df["role"] = role_name
    df["cast_order"] = pd.NA
    return df


def prepare_tv_persons(tv):
    directors_clean = clean_roles(tv, column="directors", role_name="director")
    writers_clean = clean_roles(tv, column="writers", role_name="writer")
    actors_clean = clean_roles(tv, column="top_cast_ids", role_name="actor")
    actors_clean["cast_order"] = actors_clean.groupby("imdb_id").cumcount() + 1
    df = pd.concat([directors_clean, writers_clean, actors_clean], ignore_index=True)
    df["cast_order"] = df["cast_order"].astype("Int64")
    return df


def check_accent(word):
    normalized = unicodedata.normalize("NFKD", word.lower())
    result = ""

    for char in normalized:
        if unicodedata.combining(char) == 0:
            result += char

    return result


tv_persons_df = prepare_tv_persons(tv=tv_shows)

# print(tv_persons_df.shape)
# print(tv_persons_df.head(10))
# print(tv_persons_df.dtypes)
# print(tv_persons_df["role"].value_counts())


genres_df = prepare_lookup_table(
    tv=tv_shows, column="genres", separator=",", output_column="genre_name"
)
new_genres_df = filter_new_records(df=genres_df, table="genres", column="genre_name")

keywords_df = prepare_lookup_table(
    tv=tv_shows, column="keywords_name", separator=" | ", output_column="keyword_name"
)
new_keywords_df = filter_new_records(
    df=keywords_df, table="keywords", column="keyword_name"
)

countries_df = prepare_lookup_table(
    tv=tv_shows, column="origin_country", separator=" | ", output_column="country_code"
)
new_countries_df = filter_new_records(
    df=countries_df, table="countries", column="country_code"
)

production_companies_df = prepare_lookup_table(
    tv=tv_shows,
    column="production_companies",
    separator=" | ",
    output_column="company_name",
)

new_production_companies_df = filter_new_records(
    df=production_companies_df, table="production_companies", column="company_name"
)

networks_df = prepare_lookup_table(
    tv=tv_shows, column="networks", separator=" | ", output_column="network_name"
)

creators_df = prepare_lookup_table(
    tv=tv_shows, column="creator_names", separator=" | ", output_column="creator_name"
)

persons_df = prepare_persons(person=tv_persons)
new_persons_df = filter_new_records(df=persons_df, table="persons", column="person_id")

tv_series_df = prepare_tv(tv=tv_shows)

tv_genres_df = prepare_junction_table(
    tv=tv_shows, column="genres", separator=",", rename_column="genre_name"
)

tv_keywords_df = prepare_junction_table(
    tv=tv_shows, column="keywords_name", separator=" | ", rename_column="keyword_name"
)

tv_countries_df = prepare_junction_table(
    tv=tv_shows, column="origin_country", separator=" | ", rename_column="country_code"
)

tv_companies_df = prepare_junction_table(
    tv=tv_shows,
    column="production_companies",
    separator=" | ",
    rename_column="company_name",
)

tv_networks_df = prepare_junction_table(
    tv=tv_shows, column="networks", separator=" | ", rename_column="network_name"
)

tv_creators_df = prepare_junction_table(
    tv=tv_shows, column="creator_names", separator=" | ", rename_column="creator_name"
)

TABLE_LIST = {
    "genres": new_genres_df,
    "keywords": new_keywords_df,
    "countries": new_countries_df,
    "production_companies": new_production_companies_df,
    "networks": networks_df,
    "creators": creators_df,
    "persons": new_persons_df,
    "tv_shows": tv_series_df,
    "tv_genres": tv_genres_df,
    "tv_keywords": tv_keywords_df,
    "tv_companies": tv_companies_df,
    "tv_networks": tv_networks_df,
    "tv_creators": tv_creators_df,
    "tv_persons": tv_persons_df,
    "tv_countries": tv_countries_df,
}

EMPTY_STRING_COLUMNS = {
    "genres": ["genre_name"],
    "keywords": ["keyword_name"],
    "countries": ["country_code"],
    "production_companies": ["company_name"],
    "networks": ["network_name"],
    "creators": ["creator_name"],
    "persons": ["person_id", "person_name"],
    "tv_shows": [
        "imdb_id",
        "primary_title",
        "original_title",
        "title_type",
        "original_language",
        "status",
        "overview",
        "poster_path",
        "backdrop_path",
        "tagline",
    ],
    "tv_genres": ["imdb_id", "genre_name"],
    "tv_keywords": ["imdb_id", "keyword_name"],
    "tv_countries": ["imdb_id", "country_code"],
    "tv_companies": ["imdb_id", "company_name"],
    "tv_networks": ["imdb_id", "network_name"],
    "tv_creators": ["imdb_id", "creator_name"],
    "tv_persons": ["imdb_id", "person_id", "role"],
}

MAX_STRING_LENGTH_COLUMNS = {
    "genres": ["genre_name"],
    "keywords": ["keyword_name"],
    "countries": ["country_code"],
    "production_companies": ["company_name"],
    "networks": ["network_name"],
    "creators": ["creator_name"],
    "persons": ["person_id", "person_name"],
    "tv_shows": [
        "imdb_id",
        "primary_title",
        "original_title",
        "title_type",
        "original_language",
        "status",
        "poster_path",
        "backdrop_path",
    ],
    "tv_genres": ["imdb_id", "genre_name"],
    "tv_keywords": ["imdb_id", "keyword_name"],
    "tv_countries": ["imdb_id", "country_code"],
    "tv_companies": ["imdb_id", "company_name"],
    "tv_networks": ["imdb_id", "network_name"],
    "tv_creators": ["imdb_id", "creator_name"],
    "tv_persons": ["imdb_id", "person_id", "role"],
}

MIN_STRING_LENGTH_COLUMNS = {
    "countries": ["country_code"],
    "tv_countries": ["country_code"],
}

CASE_ACCENT_COLUMNS = {
    "genres": ["genre_name"],
    "keywords": ["keyword_name"],
    "countries": ["country_code"],
    "persons": ["person_id"],
    "tv_shows": ["imdb_id"],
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


DIRECT_LOAD_TABLES = {
    "genres": new_genres_df,
    "keywords": new_keywords_df,
    "countries": new_countries_df,
    "production_companies": new_production_companies_df,
    "persons": new_persons_df,
    "networks": networks_df,
    "creators": creators_df,
}


def insert_table(df_name, table_name, chunksize=None, first_load=True):
    with engine.begin() as conn:
        if df_name.empty:
            print(f"Skipped {table_name}: no new records.")
            return

        count_query = f"select count(*) from {table_name};"
        before_count = conn.execute(text(count_query)).scalar()
        if first_load and before_count > 0:
            print(f"Skipped {table_name}: already contains {before_count} rows.")
            return

        print(f"{table_name} row count before insert is: {before_count}")
        df_name.to_sql(
            name=table_name,
            con=conn,
            if_exists="append",
            index=False,
            chunksize=chunksize,
        )
        after_count = conn.execute(text(count_query)).scalar()
        if after_count == len(df_name) + before_count:
            print(f"{table_name} row count after insert is: {after_count}")
        else:
            raise ValueError("Row count not matched")


def verify_foreign_keys(child_df, child_column, parent_table, parent_column):
    with engine.connect() as conn:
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


# print(new_persons_df["person_id"].duplicated().sum())

# print(new_keywords_df["keyword_name"].duplicated().sum())
# print(keyword_list)


# with engine.connect() as conn:
# 	keyword_list = new_keywords_df["keyword_name"].to_list()
# 	query = text(
# 		"SELECT keyword_name FROM keywords WHERE keyword_name IN :keywords"
# 	).bindparams(bindparam("keywords", expanding=True))
# 	matching_keywords = conn.execute(query, {"keywords": keyword_list}).scalars().all()
# 	for table in DIRECT_LOAD_TABLES:
# 		column_query = text(f"show columns from {table};")
# 		columns = conn.execute(
# 			column_query,
# 		).fetchall()
# 		print(f"Table: \n {table}")
# 		for row in columns:
# 			print(row)
# 	print(matching_keywords)
# 	print(len(matching_keywords))


for table, dataframe in DIRECT_LOAD_TABLES.items():
    if table == "persons":
        insert_table(
            df_name=dataframe, table_name=table, chunksize=5000, first_load=False
        )
    elif table not in ["networks", "creators"]:
        insert_table(df_name=dataframe, table_name=table, first_load=False)
    else:
        insert_table(df_name=dataframe, table_name=table)

print(f"IMDb IDs No. of duplicate: \n {tv_series_df['imdb_id'].duplicated().sum()}")
print(
    f"TMDb IDs No. of duplicate: \n {tv_series_df['tmdb_id'].dropna().duplicated().sum()}"
)

insert_table(
    df_name=tv_series_df, table_name="tv_shows", chunksize=5000, first_load=True
)

countries_missing_set = verify_foreign_keys(
    child_df=tv_countries_df,
    child_column="country_code",
    parent_table="countries",
    parent_column="country_code",
)
missing_tv_ids_countries_set = verify_foreign_keys(
    child_df=tv_countries_df,
    child_column="imdb_id",
    parent_table="tv_shows",
    parent_column="imdb_id",
)

if countries_missing_set or missing_tv_ids_countries_set:
    raise ValueError("tv_countries df contains missing IDs")

insert_table(
    df_name=tv_countries_df, table_name="tv_countries", chunksize=5000, first_load=True
)

print(
    f"tv_persons_df duplicated:\n {tv_persons_df.duplicated(subset=['imdb_id', 'person_id', 'role']).sum()}"
)

missing_tv_id_persons_set = verify_foreign_keys(
    child_df=tv_persons_df,
    child_column="imdb_id",
    parent_table="tv_shows",
    parent_column="imdb_id",
)

missing_person_ids_set = verify_foreign_keys(
    child_df=tv_persons_df,
    child_column="person_id",
    parent_table="persons",
    parent_column="person_id",
)

if missing_tv_id_persons_set:
    raise ValueError(
        "tv_person_df contains IDs that do not exist in the tv_shows table."
    )
missing_person_mask = tv_persons_df["person_id"].isin(missing_person_ids_set)
final_tv_person_df = tv_persons_df[~missing_person_mask]
print(f"Rows removed: {missing_person_mask.sum()}")
insert_table(
    df_name=final_tv_person_df, table_name="tv_persons", chunksize=5000, first_load=True
)


mapped_tv_genres_df = map_lookup_ids(
    child_df=tv_genres_df,
    child_column="genre_name",
    parent_table="genres",
    parent_column="genre_name",
    id_column="genre_id",
)
final_tv_genres_df = mapped_tv_genres_df[["imdb_id", "genre_id"]]

print(final_tv_genres_df.duplicated(subset=["imdb_id", "genre_id"]).sum())


missing_tv_ids_genres_set = verify_foreign_keys(
    child_df=final_tv_genres_df,
    child_column="imdb_id",
    parent_table="tv_shows",
    parent_column="imdb_id",
)

if missing_tv_ids_genres_set:
    raise ValueError("tv_genres contains missing IMDb IDs.")

insert_table(
    df_name=final_tv_genres_df,
    table_name="tv_genres",
    chunksize=5000,
)

mapped_tv_keywords_df = map_lookup_ids(
    child_df=tv_keywords_df,
    child_column="keyword_name",
    parent_table="keywords",
    parent_column="keyword_name",
    id_column="keyword_id",
)
final_tv_keywords_df = mapped_tv_keywords_df[["imdb_id", "keyword_id"]]

print(final_tv_keywords_df.duplicated(subset=["imdb_id", "keyword_id"]).sum())


missing_tv_id_keywords_set = verify_foreign_keys(
    child_df=final_tv_keywords_df,
    child_column="imdb_id",
    parent_table="tv_shows",
    parent_column="imdb_id",
)

if missing_tv_id_keywords_set:
    raise ValueError("tv_keywords contains missing IMDb IDs.")

insert_table(
    df_name=final_tv_keywords_df,
    table_name="tv_keywords",
    chunksize=5000,
)

mapped_tv_companies_df = map_lookup_ids(
    child_df=tv_companies_df,
    child_column="company_name",
    parent_table="production_companies",
    parent_column="company_name",
    id_column="company_id",
)
final_tv_companies_df = mapped_tv_companies_df[["imdb_id", "company_id"]]

print(final_tv_companies_df.duplicated(subset=["imdb_id", "company_id"]).sum())


missing_tv_id_companies_set = verify_foreign_keys(
    child_df=final_tv_companies_df,
    child_column="imdb_id",
    parent_table="tv_shows",
    parent_column="imdb_id",
)

if missing_tv_id_companies_set:
    raise ValueError("tv_companies contains missing IMDb IDs.")

insert_table(
    df_name=final_tv_companies_df,
    table_name="tv_companies",
    chunksize=5000,
)

mapped_tv_networks_df = map_lookup_ids(
    child_df=tv_networks_df,
    child_column="network_name",
    parent_table="networks",
    parent_column="network_name",
    id_column="network_id",
)
final_tv_networks_df = mapped_tv_networks_df[["imdb_id", "network_id"]]

print(final_tv_networks_df.duplicated(subset=["imdb_id", "network_id"]).sum())


missing_tv_id_networks_set = verify_foreign_keys(
    child_df=final_tv_networks_df,
    child_column="imdb_id",
    parent_table="tv_shows",
    parent_column="imdb_id",
)

if missing_tv_id_networks_set:
    raise ValueError("tv_networks contains missing IMDb IDs.")

insert_table(
    df_name=final_tv_networks_df,
    table_name="tv_networks",
    chunksize=5000,
)

mapped_tv_creators_df = map_lookup_ids(
    child_df=tv_creators_df,
    child_column="creator_name",
    parent_table="creators",
    parent_column="creator_name",
    id_column="creator_id",
)
final_tv_creators_df = mapped_tv_creators_df[["imdb_id", "creator_id"]]

print(final_tv_creators_df.duplicated(subset=["imdb_id", "creator_id"]).sum())


missing_tv_id_creators_set = verify_foreign_keys(
    child_df=final_tv_creators_df,
    child_column="imdb_id",
    parent_table="tv_shows",
    parent_column="imdb_id",
)

if missing_tv_id_creators_set:
    raise ValueError("tv_creators contains missing IMDb IDs.")

insert_table(
    df_name=final_tv_creators_df,
    table_name="tv_creators",
    chunksize=5000,
)

with engine.connect() as conn:
    for table in TABLE_LIST:
        count_query = text(f"select count(*) from {table};")
        count = conn.execute(count_query).scalar()
        print(f"{table}: {count}")
