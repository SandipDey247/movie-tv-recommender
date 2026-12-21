import os
import pathlib

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.engine import URL

pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("display.width", 200)

ROOT = pathlib.Path(__file__).resolve().parents[3]
PROCESSED_DIR = ROOT / "data" / "processed"
INPUT_FILE = PROCESSED_DIR / "episodes_with_cast.csv"
PERSONS_FILE = PROCESSED_DIR / "episodes_persons.csv"


CHUNK_SIZE = 50000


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
    "season_number",
    "episode_number",
    "release_year",
    "runtime_minutes",
    "imdb_votes",
]

PERSON_COLUMNS = ["person_id", "person_name"]

EPISODE_COLUMNS = [
    "episode_id",
    "tv_id",
    "season_number",
    "episode_number",
    "primary_title",
    "original_title",
    "release_year",
    "runtime_minutes",
    "imdb_rating",
    "imdb_votes",
]
EPISODE_PERSON_SOURCE_COLUMNS = [
    "episode_id",
    "directors",
    "writers",
    "top_cast_ids",
]


EPISODE_PERSON_COLUMNS = ["episode_id", "person_id", "role", "cast_order"]


def filter_new_records(df, table, column):
    with engine.connect() as conn:
        query = f"select {column} from {table} "
        all_item_list = conn.execute(text(query)).scalars().all()
        already_have_mask = df[column].isin(all_item_list)
        new_item_df = df[~already_have_mask]
        print(f"{table}: {len(new_item_df)} new records")
        return new_item_df


def prepare_episode(ep):
    df = ep[EPISODE_COLUMNS].copy()
    return df


def prepare_person(person):
    df = person[PERSON_COLUMNS]
    return df


def verify_dataframe(df, table_name, p_key=None):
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
    for column, allowed_length in columns.items():
        max_length = df[column].str.len().max()
        if max_length > allowed_length:
            print(
                f"{table_name}: {column} exceeds - {max_length} > {allowed_length} length."
            )
        else:
            print(
                f"{table_name}: {column} passed validation - {max_length} <= {allowed_length}."
            )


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


def prepare_junction_table(epi, column, separator, rename_column=None, regex=False):
    df = epi[["episode_id", column]].copy()
    df[column] = df[column].str.split(separator, regex=regex)
    df = df.explode(column)
    df[column] = df[column].str.strip()
    df = df.dropna().drop_duplicates()
    empty_mask = df[column] == ""
    df = df[~empty_mask]
    if rename_column:
        df = df.rename(columns={column: rename_column})
    return df


def clean_roles(epi, column, role_name):
    df = prepare_junction_table(epi, column, separator=",", rename_column="person_id")
    df["role"] = role_name
    df["cast_order"] = pd.NA
    return df


def prepare_episode_persons(epi):
    directors_clean = clean_roles(epi, column="directors", role_name="director")
    writers_clean = clean_roles(epi, column="writers", role_name="writer")
    actors_clean = clean_roles(epi, column="top_cast_ids", role_name="actor")
    actors_clean["cast_order"] = actors_clean.groupby("episode_id").cumcount() + 1
    df = pd.concat([directors_clean, writers_clean, actors_clean], ignore_index=True)
    df["cast_order"] = df["cast_order"].astype("Int64")
    return df


def get_existing_ids(table, column):
    with engine.connect() as conn:
        query = text(f"select distinct {column} from {table}")
        results = conn.execute(query).scalars().fetchall()
        return set(results)


def load_episode_persons(chunk=CHUNK_SIZE):
    reader = pd.read_csv(
        INPUT_FILE,
        keep_default_na=False,
        na_values=[""],
        chunksize=chunk,
        usecols=EPISODE_PERSON_SOURCE_COLUMNS,
    )
    with engine.begin() as conn:
        query = "select count(*) from episode_persons;"
        before_count = conn.execute(text(query)).scalar()

    if before_count > 0:
        print(f"Table already has {before_count} rows.")
        return

    existing_episodes_id = get_existing_ids("episodes", "episode_id")
    existing_persons_id = get_existing_ids("persons", "person_id")
    print(
        f"total existing persons {len(existing_persons_id)}:\n total existing episodes {len(existing_episodes_id)}"
    )
    total_prepared = 0
    total_skipped_episodes = 0
    total_skipped_persons = 0
    total_valid = 0

    for chunk_number, chunk_df in enumerate(reader, start=1):
        episode_persons_df = prepare_episode_persons(chunk_df)
        if episode_persons_df.empty:
            print(f"Chunk {chunk_number}: No episode person row found.")
            continue

        valid_episode_mask = episode_persons_df["episode_id"].isin(existing_episodes_id)
        valid_person_mask = episode_persons_df["person_id"].isin(existing_persons_id)

        skipped_episodes = episode_persons_df[~valid_episode_mask]
        total_skipped_episodes += len(skipped_episodes)

        skipped_persons = episode_persons_df[~valid_person_mask]
        total_skipped_persons += len(skipped_persons)

        combined_mask = valid_episode_mask & valid_person_mask

        valid_episode_persons_df = episode_persons_df[combined_mask]

        total_valid += len(valid_episode_persons_df)
        insert_table(
            df_name=valid_episode_persons_df,
            table_name="episode_persons",
            chunksize=10000,
            first_load=False,
        )

        total_prepared += len(episode_persons_df)
        print(
            f"Chunk {chunk_number}: prepared {len(episode_persons_df)} rows, total prepared  {total_prepared}."
        )

    print(f"Invalid episode relationships: {total_skipped_episodes}")
    print(f"Invalid person relationships: {total_skipped_persons}")
    print(f"Total valid relationship: {total_valid}")


def main():
    episodes = pd.read_csv(
        INPUT_FILE,
        keep_default_na=False,
        na_values=[""],
        dtype={col: "Int64" for col in INT_COLUMNS},
    )
    persons = pd.read_csv(PERSONS_FILE, keep_default_na=False, na_values=[""])
    episodes_df = prepare_episode(episodes)
    persons_df = prepare_person(persons)
    new_persons_df = filter_new_records(
        df=persons_df, table="persons", column="person_id"
    )

    TABLE_DICT = {
        "episodes": episodes_df,
        "persons": new_persons_df,
    }

    EMPTY_STRING_COLUMNS = {
        "episodes": [
            "episode_id",
            "tv_id",
            "primary_title",
            "original_title",
        ],
        "persons": [
            "person_id",
            "person_name",
        ],
    }

    MAX_STRING_LENGTH_COLUMNS = {
        "episodes": {
            "episode_id": 20,
            "tv_id": 20,
            "primary_title": 500,
            "original_title": 500,
        },
        "persons": {
            "person_id": 20,
            "person_name": 255,
        },
    }

    for name, df in TABLE_DICT.items():
        verify_dataframe(df, name)
        empty_string_column = EMPTY_STRING_COLUMNS.get(name)
        max_string_column = MAX_STRING_LENGTH_COLUMNS.get(name)

        if empty_string_column is not None:
            verify_empty_string(df, name, empty_string_column)

        if max_string_column is not None:
            verify_max_string_length(df, name, max_string_column)

    print(episodes_df["episode_id"].duplicated().sum())
    print(new_persons_df["person_id"].duplicated().sum())

    episodes_missing_set = verify_foreign_keys(
        child_df=episodes_df,
        child_column="tv_id",
        parent_table="tv_shows",
        parent_column="imdb_id",
    )

    if episodes_missing_set:
        raise ValueError("Some TV series IDs missing from tv shows.")

    insert_table(
        df_name=episodes_df,
        table_name="episodes",
        chunksize=CHUNK_SIZE,
        first_load=True,
    )

    insert_table(
        df_name=new_persons_df,
        table_name="persons",
        chunksize=CHUNK_SIZE,
        first_load=False,
    )

    episode_persons_df = prepare_episode_persons(episodes.head(100))

    verify_dataframe(episode_persons_df, "episode_persons")
    print(episode_persons_df["role"].value_counts())
    print(episode_persons_df[episode_persons_df["role"] == "actor"].head(20))
    print(
        episode_persons_df.duplicated(subset=["episode_id", "person_id", "role"]).sum()
    )


if __name__ == "__main__":
    main()
    load_episode_persons()
