from pathlib import Path

import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sklearn.preprocessing import normalize
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "movies_features.csv"

FIELD_WEIGHTS = {
    "genres_clean": 1.0,
    "directors_clean": 0.7,
    "writers_clean": 0.5,
    "actors_clean": 0.8,
}

TOP_N = 10


def build_matrix(movies):
    blocks = []
    for column, weight in FIELD_WEIGHTS.items():
        vectorizer = TfidfVectorizer(token_pattern=r"[^\s]+")
        blocks.append(vectorizer.fit_transform(movies[column].fillna("")) * weight)

    matrix = normalize(hstack(blocks).tocsr())
    print(f"{len(movies):,} movies, {matrix.shape[1]:,} feature dimensions")
    return matrix


def get_similarities(matrix, movie_index):
    # Select one movie's feature vector
    film = matrix[movie_index]

    # Calculate similarity against all movies
    similarity_score = linear_kernel(film, matrix)
    # Return similarity scores
    return similarity_score


def get_movies():
    return pd.read_csv(INPUT_FILE)


def get_title(movies):
    title = input("Enter movie title: ").strip().lower()
    while title is None or title == "":
        print("Please enter a movie title")
        title = input("Enter movie title: ").strip().lower()
    if title:
        matches = movies[movies["primary_title"].str.lower() == title]
        while len(matches) == 0:
            print("Movie with similar titles not found!")
            title = input("Enter movie title: ").strip().lower()
            matches = movies[movies["primary_title"].str.lower() == title]

        if len(matches) == 1:
            title_index = matches.index[0]

        if len(matches) > 1:
            matched_year = set(matches["release_year"])
            available_years = ", ".join(map(str, sorted(matched_year)))
            while True:
                try:
                    year = int(
                        input(
                            f"Movies with similar titles found! {available_years}. Please enter a year among these years:"
                        )
                    )

                except ValueError:
                    print("Please enter a numeric year:")
                    continue

                if year in matched_year:
                    selected = matches[matches["release_year"] == year]
                    title_index = selected.index[0]
                    break
    return title_index


def main():
    movies = get_movies()
    matrix = build_matrix(movies)
    print(matrix.shape)
    title_index = get_title(movies)
    scores = get_similarities(matrix, title_index)
    flatten_score = scores.flatten()
    flatten_score[title_index] = -1
    top_scores_index = flatten_score.argsort()[::-1][:TOP_N]
    recommendations = movies.iloc[top_scores_index].copy()
    recommendations["similarity_score"] = flatten_score[top_scores_index]
    print(recommendations[["original_title", "genres", "similarity_score"]])


if __name__ == "__main__":
    main()
