import os

import pycountry
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from src.recommender import Recommender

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
flask_app_object = Flask(__name__)
recommender = Recommender()


def number_of_total_movies():
    with engine.begin() as conn:
        result = conn.execute(text("select count(*) from movies;")).scalar()
    return result


def get_popular_movies():
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "select imdb_id, primary_title, release_year, imdb_rating, imdb_votes, poster_path from movies"
                " order by imdb_votes desc limit 10;"
            )
        )
        movies = result.fetchall()
    return movies


def escape_like(value: str) -> str:
    return value.replace("!", "!!").replace("_", "!_").replace("%", "!%")


def search_movies(query: str, limit: int = 20):
    pattern = f"%{escape_like(query.lower().strip())}%"
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "select imdb_id, primary_title, release_year, imdb_rating, imdb_votes, poster_path from movies where"
                " lower(primary_title) like :pattern escape '!' or lower(original_title) like :pattern escape '!' or"
                " exists (select 1  from movie_alternative_titles where movies.imdb_id ="
                " movie_alternative_titles.imdb_id and alternative_title collate utf8mb4_0900_ai_ci like :pattern "
                "escape '!')  order by imdb_votes desc limit :limit;"
            ),
            {"pattern": pattern, "limit": limit},
        ).fetchall()

    return result


def get_movie_details(imdb_id: str):
    imdb_id = imdb_id.strip().lower()
    with engine.begin() as conn:
        result = conn.execute(
            text("select * from movies where imdb_id = :imdb_id;"),
            {"imdb_id": imdb_id},
        ).fetchone()
    return result


def get_movie_genres(imdb_id: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        result = conn.execute(
            text(
                "select genres.genre_name from genres inner join movie_genres on "
                "genres.genre_id = movie_genres.genre_id where movie_genres.imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


def get_movie_persons(imdb_id: str, role: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        role = role.strip().lower()
        result = conn.execute(
            text(
                "select persons.person_name from persons inner join movie_persons on"
                " persons.person_id = movie_persons.person_id where role = :role and "
                "movie_persons.imdb_id = :imdb_id order by movie_persons.cast_order asc;"
            ),
            {"imdb_id": imdb_id, "role": role},
        ).fetchall()
    return result


def get_movie_keywords(imdb_id: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        result = conn.execute(
            text(
                "select keywords.keyword_name from keywords inner join movie_keywords on "
                "keywords.keyword_id = movie_keywords.keyword_id where movie_keywords.imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


def get_movie_companies(imdb_id: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        result = conn.execute(
            text(
                "select production_companies.company_name from production_companies inner join movie_companies on "
                "production_companies.company_id = movie_companies.company_id where movie_companies.imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


def get_movie_collection(collection_id: int):
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "select collection_name from collections where collection_id = :collection_id;"
            ),
            {"collection_id": collection_id},
        ).fetchone()
    return result


def get_movie_countries(imdb_id: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        result = conn.execute(
            text("select country_code from movie_countries where imdb_id = :imdb_id;"),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


def get_available_languages():
    with engine.begin() as conn:
        result = (
            conn.execute(
                text(
                    "select distinct original_language from movies where original_language is not null and original_language <> '' order by original_language;"
                ),
            )
            .scalars()
            .all()
        )
        return result


def get_available_countries():
    with engine.begin() as conn:
        result = (
            conn.execute(
                text("select country_code from countries order by country_code;"),
            )
            .scalars()
            .all()
        )
        return result


def get_languages_name():
    languages = get_available_languages()
    full_name_languages = {}
    for language in languages:
        language_names = pycountry.languages.get(alpha_2=language)
        if language_names:
            full_name = language_names.name
            full_name_languages[language] = full_name
        else:
            full_name_languages[language] = language
    return full_name_languages


def get_countries_name():
    countries = get_available_countries()
    full_name_countries = {}
    for country in countries:
        country_names = pycountry.countries.get(alpha_2=country)
        if country_names:
            full_name = country_names.name
            full_name_countries[country] = full_name
        else:
            full_name_countries[country] = country
    return full_name_countries


@flask_app_object.route("/")
def homepage():
    num_movies = number_of_total_movies()
    top_10_movies = get_popular_movies()
    return render_template(
        "index.html", total_movies=num_movies, top_movies=top_10_movies
    )


@flask_app_object.route("/search")
def search():
    query = (request.args.get("query") or "").strip()
    results = search_movies(query) if query else []
    return render_template("search.html", search_query=query, search_results=results)


@flask_app_object.route("/api/search")
def autocomplete_search():
    query = (request.args.get("query") or "").strip()
    if len(query) >= 2:
        sqlalchemy_rows = search_movies(query, limit=5)
        dict_list = [dict(row._mapping) for row in sqlalchemy_rows]
        result = jsonify(dict_list)

    else:
        result = jsonify([])
    return result


@flask_app_object.route("/movie/<imdb_id>")
def get_details(imdb_id: str):
    movie = get_movie_details(imdb_id)
    if movie is None:
        abort(404)
    imdb_id = movie.imdb_id
    language = (request.args.get("language") or "").strip().lower()
    country = (request.args.get("country") or "").strip().upper()
    genres = get_movie_genres(imdb_id)
    directors = get_movie_persons(imdb_id, "director")
    writers = get_movie_persons(imdb_id, "writer")
    actors = get_movie_persons(imdb_id, "actor")
    keywords = get_movie_keywords(imdb_id)
    production_companies = get_movie_companies(imdb_id)
    countries = get_movie_countries(imdb_id)
    collection_id = movie.collection_id
    collection = (
        get_movie_collection(collection_id) if collection_id is not None else None
    )
    available_languages = get_languages_name()
    if language not in available_languages:
        language = ""
    available_countries = get_countries_name()
    if country not in available_countries:
        country = ""
    recommendations_df = recommender.recommend(
        imdb_id, language=language, country=country
    )
    if recommendations_df is not None:
        recommendations_df["poster_path"] = recommendations_df["poster_path"].fillna("")

        recommendations = recommendations_df[
            [
                "imdb_id",
                "primary_title",
                "release_year",
                "imdb_rating",
                "imdb_votes",
                "poster_path",
                "ranking_score",
            ]
        ].to_dict(orient="records")
    else:
        recommendations = []
    return render_template(
        "movie.html",
        movie=movie,
        selected_language=language,
        selected_country=country,
        genres=genres,
        directors=directors,
        writers=writers,
        actors=actors,
        keywords=keywords,
        companies=production_companies,
        countries=countries,
        collection=collection,
        available_languages=available_languages,
        available_countries=available_countries,
        recommendations=recommendations,
    )


if __name__ == "__main__":
    flask_app_object.run(debug=True, use_reloader=False)
