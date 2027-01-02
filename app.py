import math
import os

import certifi
import pycountry
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from src.movies.recommender import Recommender
from src.tv.tv_recommender import TVRecommender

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

connect_args = {}
if os.getenv("MYSQL_SSL") == "true":
    connect_args = {"ssl_ca": certifi.where(),
                    "ssl_verify_cert": True,
                    "ssl_verify_identity": True}
engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True)

flask_app_object = Flask(__name__)
movie_recommender = Recommender()
tv_recommender = TVRecommender()


def number_of_total_movies():
    with engine.begin() as conn:
        result = conn.execute(text("select count(*) from movies;")).scalar()
    return result


def number_of_total_tv_series():
    with engine.begin() as conn:
        result = conn.execute(text("select count(*) from tv_shows;")).scalar()
    return result


def get_popular_movies():
    with engine.begin() as conn:
        top_movies = conn.execute(
            text(
                "select imdb_id, primary_title, release_year, imdb_rating, imdb_votes, poster_path from movies"
                " order by imdb_votes desc limit 10;"
            )
        ).fetchall()

    return top_movies


def get_all_movies(limit: int = 20, offset: int = 0):
    with engine.begin() as conn:
        all_movies = conn.execute(
            text(
                "select imdb_id, primary_title, release_year, imdb_rating, imdb_votes, poster_path from movies"
                " order by imdb_votes desc, imdb_id asc limit :limit offset :offset;"
            ),
            {"limit": limit, "offset": offset},
        ).fetchall()

    return all_movies


def get_all_tv_series(limit: int = 20, offset: int = 0):
    with engine.begin() as conn:
        all_tv_series = conn.execute(
            text(
                "select imdb_id, primary_title, title_type, release_year, end_year, number_of_seasons, status,"
                " imdb_rating, imdb_votes, poster_path from tv_shows order by imdb_votes desc, imdb_id asc limit "
                ":limit offset :offset;"
            ),
            {"limit": limit, "offset": offset},
        ).fetchall()
        return all_tv_series


# print(len(get_all_movies(limit=20, offset=0)))
# print(len(get_all_movies(limit=20, offset=20)))
#
# print(len(get_all_tv_series(limit=20, offset=0)))
# print(len(get_all_tv_series(limit=20, offset=20)))


def get_popular_tv_series():
    with engine.begin() as conn:
        top_tv_series = conn.execute(
            text(
                "select imdb_id, primary_title, title_type, release_year, end_year, number_of_seasons, status,"
                " imdb_rating, imdb_votes, poster_path from tv_shows order by imdb_votes desc limit 10;"
            )
        ).fetchall()
        return top_tv_series


def escape_like(value: str) -> str:
    return value.replace("!", "!!").replace("_", "!_").replace("%", "!%")


def search_autocomplete_data():
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "select imdb_id, primary_title, 'movie' as media_type, original_title, release_year, imdb_votes from "
                "movies union all select imdb_id, primary_title, 'tv' as media_type, original_title, release_year, "
                "imdb_votes from tv_shows order by imdb_votes desc;"
            ),
        ).fetchall()
    return result


# for query in ["dark", "batman", "breaking bad", "inception", "xyzabc"]:
#     start = perf_counter()
#     results = search_autocomplete(query)
#     print(f"{query}: {perf_counter() - start:.4f} seconds | {len(results)} results")


def search_media(query: str, limit: int = 20):
    pattern = f"%{escape_like(query.lower().strip())}%"
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "(select imdb_id, primary_title, 'movie' as media_type, release_year, imdb_rating, imdb_votes, "
                "poster_path from movies where lower(primary_title) like :pattern escape '!'  or lower(original_title) "
                "like :pattern escape '!' or exists (select 1 from movie_alternative_titles where movies.imdb_id = "
                "movie_alternative_titles.imdb_id and alternative_title collate utf8mb4_0900_ai_ci like :pattern escape"
                " '!') order by  imdb_votes desc limit :limit) union all (select imdb_id, primary_title, 'tv' as "
                "media_type, release_year, imdb_rating, imdb_votes, poster_path from tv_shows where "
                "lower(primary_title) like :pattern escape '!' or lower(original_title) like :pattern escape '!' order "
                "by imdb_votes desc limit :limit) order by imdb_votes desc limit :limit;"
            ),
            {"pattern": pattern, "limit": limit},
        ).fetchall()
    return result


# results = search_media("dark", limit=10)
#
# for row in results:
#     print(row.primary_title, row.media_type, row.imdb_votes)

# start = perf_counter()
#
# search_movies("dark", limit=5)
# print(f"Old search: {perf_counter() - start:.4f} seconds")
#
# start = perf_counter()
# search_media("dark", limit=5)
# print(f"Combined search: {perf_counter() - start:.4f} seconds")
# for i in range(3):
#     start = perf_counter()
#     search_media("dark", limit=5)
#     print(f"Combined search: {perf_counter() - start:.4f} seconds")
#
#     start = perf_counter()
#     search_movies("dark", limit=5)
#     print(f"Old search: {perf_counter() - start:.4f} seconds")


# for query in ["dark", "batman", "breaking bad", "inception", "xyzabc"]:
#     start = perf_counter()
#     results = search_media(query, limit=5)
#     print(f"{query}: {perf_counter() - start:.4f} seconds | {len(results)} results")


def get_movie_details(imdb_id: str):
    imdb_id = imdb_id.strip().lower()
    with engine.begin() as conn:
        result = conn.execute(
            text("select * from movies where imdb_id = :imdb_id;"),
            {"imdb_id": imdb_id},
        ).fetchone()
    return result


def get_tv_series_details(imdb_id: str):
    imdb_id = imdb_id.strip().lower()
    with engine.begin() as conn:
        result = conn.execute(
            text("select * from tv_shows where imdb_id = :imdb_id;"),
            {"imdb_id": imdb_id},
        ).fetchone()
    return result


def get_genres(imdb_id: str, media_type: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        media_type = media_type.strip().lower()
        junction_tables = {
            "movie": "movie_genres",
            "tv": "tv_genres",
        }
        junction_table = junction_tables[media_type]
        result = conn.execute(
            text(
                f"select genres.genre_name from genres inner join {junction_table} on genres.genre_id ="
                f" {junction_table}.genre_id where {junction_table}.imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


# print(get_genres("tt1375666", "movie"))
# print(get_genres("tt0903747", "tv"))


def get_persons(imdb_id: str, media_type: str, role: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        role = role.strip().lower()
        media_type = media_type.strip().lower()
        junction_tables = {
            "movie": "movie_persons",
            "tv": "tv_persons",
        }
        junction_table = junction_tables[media_type]
        result = conn.execute(
            text(
                f"select persons.person_name from persons inner join {junction_table} on persons.person_id = "
                f"{junction_table}.person_id where {junction_table}.role = :role and {junction_table}.imdb_id = "
                f":imdb_id order by {junction_table}.cast_order asc;"
            ),
            {"imdb_id": imdb_id, "role": role},
        ).fetchall()
    return result


# print(get_persons("tt1375666", "movie", "actor"))
# print(get_persons("tt0903747", "tv", "actor"))


def get_keywords(imdb_id: str, media_type: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        media_type = media_type.strip().lower()
        junction_tables = {
            "movie": "movie_keywords",
            "tv": "tv_keywords",
        }
        junction_table = junction_tables[media_type]
        result = conn.execute(
            text(
                f"select keywords.keyword_name from keywords inner join {junction_table} on "
                f"keywords.keyword_id = {junction_table}.keyword_id where {junction_table}.imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


# print(get_keywords("tt1375666", "movie"))
# print(get_keywords("tt0903747", "tv"))


def get_companies(imdb_id: str, media_type: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        media_type = media_type.strip().lower()
        junction_tables = {
            "movie": "movie_companies",
            "tv": "tv_companies",
        }
        junction_table = junction_tables[media_type]
        result = conn.execute(
            text(
                f"select production_companies.company_name from production_companies inner join {junction_table} on "
                f"production_companies.company_id = {junction_table}.company_id where {junction_table}.imdb_id = "
                f":imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


# print(get_companies("tt1375666", "movie"))
# print(get_companies("tt0903747", "tv"))


def get_movie_collection(collection_id: int):
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "select collection_name from collections where collection_id = :collection_id;"
            ),
            {"collection_id": collection_id},
        ).fetchone()
    return result


def get_tv_networks(imdb_id: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        result = conn.execute(
            text(
                "select networks.network_name from networks inner join tv_networks on networks.network_id = "
                "tv_networks.network_id where tv_networks.imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
        return result


# print(get_tv_networks("tt0903747"))


def get_tv_creators(imdb_id: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        result = conn.execute(
            text(
                "select creators.creator_name from creators inner join tv_creators on creators.creator_id = "
                "tv_creators.creator_id where tv_creators.imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
        return result


# print(get_tv_creators("tt0903747"))


def get_countries(imdb_id: str, media_type: str):
    with engine.begin() as conn:
        imdb_id = imdb_id.strip().lower()
        media_type = media_type.strip().lower()
        junction_tables = {
            "movie": "movie_countries",
            "tv": "tv_countries",
        }
        junction_table = junction_tables[media_type]
        result = conn.execute(
            text(
                f"select country_code from {junction_table} where imdb_id = :imdb_id;"
            ),
            {"imdb_id": imdb_id},
        ).fetchall()
    return result


# print(get_countries("tt1375666", "movie"))
# print(get_countries("tt0903747", "tv"))


def get_available_languages(media_type: str):
    with engine.begin() as conn:
        media_type = media_type.strip().lower()
        media_tables = {
            "movie": "movies",
            "tv": "tv_shows",
        }
        media_table = media_tables[media_type]
        result = (
            conn.execute(
                text(
                    f"select original_language from {media_table} where original_language is not null and "
                    f"original_language <> '' group by original_language order by count(*) desc, original_language asc;"
                ),
            )
            .scalars()
            .all()
        )
        return result


# print(get_available_languages("movie"))
# print(get_available_languages("tv"))


def get_available_countries(media_type: str):
    with engine.begin() as conn:
        media_type = media_type.strip().lower()
        media_tables = {
            "movie": "movie_countries",
            "tv": "tv_countries",
        }
        media_table = media_tables[media_type]
        result = (
            conn.execute(
                text(
                    f"select country_code from {media_table} group by country_code order by count(*) desc, "
                    f"country_code asc;"
                ),
            )
            .scalars()
            .all()
        )
        return result


# print(get_available_countries("movie"))
# print(get_available_countries("tv"))


def get_languages_name(media_type: str):
    languages = get_available_languages(media_type)
    full_name_languages = {}
    for language in languages:
        language_names = pycountry.languages.get(alpha_2=language)
        if language_names:
            full_name = language_names.name
            full_name_languages[language] = full_name
        else:
            full_name_languages[language] = language
    return full_name_languages


# print(get_languages_name("movie"))
# print(get_languages_name("tv"))


def get_countries_name(media_type: str):
    countries = get_available_countries(media_type)
    full_name_countries = {}
    for country in countries:
        country_names = pycountry.countries.get(alpha_2=country)
        if country_names:
            full_name = country_names.name
            full_name_countries[country] = full_name
        else:
            full_name_countries[country] = country
    return full_name_countries


# print(get_countries_name("movie"))
# print(get_countries_name("tv"))

autocomplete_data = search_autocomplete_data()
# print(len(autocomplete_data))
# print(autocomplete_data[:3])


def search_autocomplete(query: str, limit: int = 5):
    query = query.lower().strip()
    result = []
    for row in autocomplete_data:
        if (
            query in (row.primary_title or "").lower()
            or query in (row.original_title or "").lower()
        ):
            result.append(row)
        if len(result) >= limit:
            break
    return result


def get_tv_seasons(imdb_id):
    imdb_id = imdb_id.strip().lower()
    with engine.begin() as conn:
        seasons = (
            conn.execute(
                text(
                    "select distinct season_number from episodes where tv_id = :imdb_id  and season_number is not null "
                    "order by season_number asc;"
                ),
                {"imdb_id": imdb_id},
            )
            .scalars()
            .fetchall()
        )
    return seasons


def get_season_episodes(imdb_id, season_number):
    imdb_id = imdb_id.strip().lower()
    season_number = int(season_number)
    with engine.begin() as conn:
        episodes = conn.execute(
            text(
                "select distinct episode_id, episode_number, primary_title, original_title, runtime_minutes, "
                "imdb_rating, imdb_votes, release_year from episodes where tv_id = :imdb_id and season_number = "
                ":season_number order by episode_number asc;"
            ),
            {"imdb_id": imdb_id, "season_number": season_number},
        ).fetchall()

    return episodes


def get_episode_details(episode_id):
    episode_id = episode_id.strip().lower()
    with engine.begin() as conn:
        details = conn.execute(
            text(
                "select episodes.*, tv_shows.primary_title as series_title, tv_shows.backdrop_path from episodes inner"
                " join tv_shows on episodes.tv_id = tv_shows.imdb_id where episodes.episode_id = :episode_id;"
            ),
            {"episode_id": episode_id},
        ).fetchone()
    return details


def get_episode_persons(episode_id, role):
    episode_id = episode_id.strip().lower()
    role = role.strip().lower()
    with engine.begin() as conn:
        details = conn.execute(
            text(
                f"select episode_persons.role, episode_persons.cast_order, persons.person_name from episode_persons "
                f"inner join persons on episode_persons.person_id = persons.person_id where episode_id = :episode_id "
                f"and episode_persons.role = :role order by episode_persons.cast_order asc;"
            ),
            {"episode_id": episode_id, "role": role},
        ).fetchall()
    return details


# for query in ["dark", "batman", "breaking bad", "inception", "xyzabc"]:
#     start = perf_counter()
#     results = search_autocomplete(query)
#     print(f"{query}: {perf_counter() - start:.4f} seconds | {len(results)} results")


@flask_app_object.route("/")
def homepage():
    num_movies = number_of_total_movies()
    num_tv = number_of_total_tv_series()
    top_10_movies = get_popular_movies()
    top_10_tv_series = get_popular_tv_series()
    return render_template(
        "index.html",
        total_movies=num_movies,
        total_series=num_tv,
        top_movies=top_10_movies,
        top_tv_series=top_10_tv_series,
    )


@flask_app_object.route("/search")
def search():
    query = (request.args.get("query") or "").strip()
    results = search_media(query) if query else []
    return render_template("search.html", search_query=query, search_results=results)


@flask_app_object.route("/api/search")
def autocomplete_search():
    query = (request.args.get("query") or "").strip()
    if len(query) >= 2:
        sqlalchemy_rows = search_autocomplete(query, limit=5)
        dict_list = [dict(row._mapping) for row in sqlalchemy_rows]
        result = jsonify(dict_list)

    else:
        result = jsonify([])
    return result


@flask_app_object.route("/movies")
def movies():
    page = request.args.get("page", 1, type=int)
    page = max(1, page)
    limit = 20
    total_movies = number_of_total_movies()
    max_page = max(1, math.ceil(total_movies / limit))
    page = min(max_page, page)
    offset = (page - 1) * limit
    movies_to_display = get_all_movies(limit=limit, offset=offset)
    return render_template(
        "movies.html",
        all_movies=movies_to_display,
        page=page,
        max_page=max_page,
        total_movies=total_movies,
    )


@flask_app_object.route("/movie/<imdb_id>")
def movie_details(imdb_id: str):
    movie = get_movie_details(imdb_id)
    if movie is None:
        abort(404)
    imdb_id = movie.imdb_id
    language = (request.args.get("language") or "").strip().lower()
    country = (request.args.get("country") or "").strip().upper()
    genres = get_genres(imdb_id, "movie")
    directors = get_persons(imdb_id, "movie", "director")
    writers = get_persons(imdb_id, "movie", "writer")
    actors = get_persons(imdb_id, "movie", "actor")
    keywords = get_keywords(imdb_id, "movie")
    production_companies = get_companies(imdb_id, "movie")
    countries = get_countries(imdb_id, "movie")
    collection_id = movie.collection_id
    collection = (
        get_movie_collection(collection_id) if collection_id is not None else None
    )
    available_languages = get_languages_name("movie")
    if language not in available_languages:
        language = ""
    available_countries = get_countries_name("movie")
    if country not in available_countries:
        country = ""
    recommendations_df = movie_recommender.recommend(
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


@flask_app_object.route("/tv")
def tv_series():
    page = request.args.get("page", 1, type=int)
    page = max(1, page)
    limit = 20
    total_tv = number_of_total_tv_series()
    max_page = max(1, math.ceil(total_tv / limit))
    page = min(max_page, page)
    offset = (page - 1) * limit
    tv_to_display = get_all_tv_series(limit=limit, offset=offset)
    return render_template(
        "tv_series.html",
        all_tv=tv_to_display,
        page=page,
        max_page=max_page,
        total_tv=total_tv,
    )


@flask_app_object.route("/tv/<imdb_id>")
def tv_details(imdb_id: str):
    tv = get_tv_series_details(imdb_id)
    if tv is None:
        abort(404)
    imdb_id = tv.imdb_id
    genres = get_genres(imdb_id, "tv")
    directors = get_persons(imdb_id, "tv", "director")
    writers = get_persons(imdb_id, "tv", "writer")
    actors = get_persons(imdb_id, "tv", "actor")
    keywords = get_keywords(imdb_id, "tv")
    production_companies = get_companies(imdb_id, "tv")
    countries = get_countries(imdb_id, "tv")
    networks = get_tv_networks(imdb_id)
    creators = get_tv_creators(imdb_id)
    language = (request.args.get("language") or "").strip().lower()
    country = (request.args.get("country") or "").strip().upper()
    seasons = get_tv_seasons(imdb_id)
    if seasons:
        selected_season = request.args.get("season", type=int)
        if selected_season not in seasons:
            selected_season = seasons[0]
        episodes = get_season_episodes(imdb_id, selected_season)
    else:
        selected_season = None
        episodes = []
    available_languages = get_languages_name("tv")
    if language not in available_languages:
        language = ""
    available_countries = get_countries_name("tv")
    if country not in available_countries:
        country = ""
    recommendations_df = tv_recommender.recommend(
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
        "tv.html",
        tv=tv,
        selected_language=language,
        selected_country=country,
        genres=genres,
        directors=directors,
        writers=writers,
        actors=actors,
        keywords=keywords,
        companies=production_companies,
        countries=countries,
        available_languages=available_languages,
        available_countries=available_countries,
        recommendations=recommendations,
        creators=creators,
        networks=networks,
        seasons=seasons,
        selected_season=selected_season,
        episodes=episodes,
    )


@flask_app_object.route("/episode/<episode_id>")
def episode_details(episode_id):
    episode = get_episode_details(episode_id)
    if not episode:
        abort(404)
    episode_actor = get_episode_persons(episode_id, "actor")
    episode_director = get_episode_persons(episode_id, "director")
    episode_writer = get_episode_persons(episode_id, "writer")
    return render_template(
        "episode.html",
        episode=episode,
        actors=episode_actor,
        directors=episode_director,
        writers=episode_writer,
    )


if __name__ == "__main__":
    flask_app_object.run(debug=True, use_reloader=False)
