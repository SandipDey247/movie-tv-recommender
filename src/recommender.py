import hashlib
import json
import zipfile
from pathlib import Path

import pandas as pd
from scipy.sparse import hstack, load_npz, save_npz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)
pd.set_option("display.width", 200)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILE = PROCESSED_DIR / "imdb_tmdb_combined_features.csv"
MATRIX_FILE = PROCESSED_DIR / "movie_feature_matrix.npz"
METADATA_FILE = PROCESSED_DIR / "matrix_metadata.json"
TEST_FILE = PROCESSED_DIR / "hash_test.csv"


FIELD_WEIGHTS = {
    "genres_clean": 1.0,
    "directors_clean": 0.5,
    "writers_clean": 0.4,
    "actors_clean": 0.6,
    "keywords_clean": 1.2,
    "overview_clean": 1.3,
}


VECTOR_CONFIG = {
    "overview": {
        "stop_words": "english",
        "ngram_range": [1, 1],
    },
    "other_features": {"token_pattern": r"[^\s]+", "ngram_range": [1, 1]},
}

TOP_N = 10
VOTE_RATIO = 0.1
VOTE_FLOOR = 1000
VOTE_CAP = 20000
COLLECTION_BONUS = 0.15


class Recommender:
    def __init__(self):
        self.movies = self.get_movies()
        self.matrix = self.load_and_build_matrix()

    def get_movies(self):
        return pd.read_csv(INPUT_FILE)

    def load_and_build_matrix(self):
        metadata = self.metadata_creation()
        if self.is_cache_valid(metadata):
            print("Loading saved feature matrix...")
            try:
                self.matrix = load_npz(MATRIX_FILE)

            except (ValueError, OSError, EOFError, zipfile.BadZipFile):
                print("cache matrix could not be loaded")
                print("Building and saving feature matrix...")
                self.matrix = self.build_matrix()
                self.save_metadata(metadata)
        else:
            print("Building and saving feature matrix...")
            self.matrix = self.build_matrix()
            self.save_metadata(metadata)

        print(self.matrix.shape)
        return self.matrix

    def metadata_creation(self):
        metadata = {}
        metadata["dataset_hash"] = self.get_file_hash(INPUT_FILE)
        metadata["field_weights"] = FIELD_WEIGHTS
        metadata["vectorizer_config"] = VECTOR_CONFIG
        return metadata

    def get_file_hash(self, file):
        with open(file, "rb") as content:
            data = content.read()
            hash_string = hashlib.sha256(data).hexdigest()
            return hash_string

    def is_cache_valid(self, metadata):
        if not MATRIX_FILE.exists():
            return False
        if not METADATA_FILE.exists():
            return False
        try:
            saved_metadata = self.load_metadata()
        except json.JSONDecodeError:
            return False
        return saved_metadata == metadata

    def build_matrix(self):
        blocks = []
        for column, weight in FIELD_WEIGHTS.items():
            if column == "overview_clean":
                params = VECTOR_CONFIG["overview"].copy()

            else:
                params = VECTOR_CONFIG["other_features"].copy()

            params["ngram_range"] = tuple(params["ngram_range"])

            vectorizer = TfidfVectorizer(**params)

            block = vectorizer.fit_transform(self.movies[column].fillna(""))

            blocks.append(block * weight)

        matrix = hstack(blocks).tocsr()
        save_npz(MATRIX_FILE, matrix)
        return matrix

    def save_metadata(self, metadata):
        with open(METADATA_FILE, "w") as metadata_file:
            json.dump(metadata, metadata_file, indent=4)

    def load_metadata(self):
        with open(METADATA_FILE, "r") as metadata_file:
            return json.load(metadata_file)

    def get_vote_threshold(self, index):
        movie = self.movies.loc[index]
        votes = movie["imdb_votes"]
        threshold_votes = min(max(VOTE_FLOOR, votes * VOTE_RATIO), VOTE_CAP)
        return threshold_votes

    def get_collection_id(self, index):
        return self.movies.loc[index, "collection_id"]

    def get_similarities(self, index):
        film = self.matrix[index]

        similarity_score = linear_kernel(film, self.matrix) / sum(
            value**2 for value in FIELD_WEIGHTS.values()
        )
        return similarity_score

    def get_title_index(self):
        title = input("Enter movie title: or to stop press esc\n").strip().lower()
        while title is None or title == "":
            print("Please enter a movie title")
            title = input("Enter movie title: or to stop press esc\n").strip().lower()
        if title == "esc":
            return None

        if title:
            matches = self.movies[self.movies["primary_title"].str.lower() == title]
            while len(matches) == 0:
                print("Movie with similar titles not found!")
                title = (
                    input("Enter movie title: or to stop press esc\n").strip().lower()
                )
                if title == "esc":
                    return None
                matches = self.movies[self.movies["primary_title"].str.lower() == title]

            if len(matches) == 1:
                title_index = matches.index[0]

            if len(matches) > 1:
                matched_year = set(matches["release_year"])
                available_years = ", ".join(map(str, sorted(matched_year)))
                while True:
                    try:
                        year = input(
                            f"Movies with similar titles found! {available_years}. Please enter a year among these years: \n"
                        )

                        if year == "esc":
                            return None

                        numeric_year = int(year)

                    except ValueError:
                        print("Please enter a numeric year:")
                        continue

                    if numeric_year in matched_year:
                        selected = matches[matches["release_year"] == numeric_year]
                        title_index = selected.index[0]
                        break
        return title_index

    def calculate_score(self, score, index, language=None, country=None):
        flatten_score = score.flatten()
        collection_id = self.get_collection_id(index)
        if pd.notna(collection_id):
            same_collection = self.movies["collection_id"] == collection_id
            flatten_score[same_collection] += COLLECTION_BONUS

        threshold_votes = self.get_vote_threshold(index)
        lesser_threshold_index = self.movies["imdb_votes"] < threshold_votes
        flatten_score[lesser_threshold_index] = -1

        flatten_score[index] = -1

        if language is not None and language.strip():
            language_mask = self.movies["original_language"] == language.lower().strip()
            flatten_score[~language_mask] = -1

        if country is not None and country.strip():
            country_mask = (
                self.movies["origin_country"].fillna("").astype(str).str.strip()
            ).str.contains(country.strip().upper(), regex=False)
            flatten_score[~country_mask] = -1

        sorted_indices = flatten_score.argsort()[::-1]
        positive_mask = flatten_score[sorted_indices] > 0
        top_scores_index = sorted_indices[positive_mask][:TOP_N]
        recommendations = self.movies.iloc[top_scores_index].copy()
        recommendations["ranking_score"] = flatten_score[top_scores_index]
        return recommendations

    def recommend(self, index, language=None, country=None):
        try:
            index = self.movies[self.movies["imdb_id"] == index].index[0]

        except IndexError:
            print(f"No ImdbId found with {index}")
            return None

        scores = self.get_similarities(index)
        recommended_10 = self.calculate_score(scores, index, language, country)

        return recommended_10


if __name__ == "__main__":
    rec = Recommender()
    print(rec.movies.shape)
    print(rec.matrix.shape)
    # while True:
    # index = rec.get_title_index()
    results = rec.recommend("tt1375666", language="hi")
    print(
        results[
            [
                "original_title",
                "original_language",
                "origin_country",
                "ranking_score",
                "imdb_votes",
            ]
        ]
    )
    print(len(results))
