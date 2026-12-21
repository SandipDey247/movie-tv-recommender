# Movie and TV recommender

Search a catalogue of **49,570 movies and 13,034 TV shows**, choose a title and explore up to ten similar titles. The Flask app supports language and country filters. Series pages also let viewers browse seasons and individual episodes.

The project uses the same IMDb and TMDB records for recommendations and analysis. The MySQL database links titles to credits and genres. Python notebooks, Excel and Power BI explore how ratings vary across titles and how production budgets relate to reported revenue.

## Findings

| Question | Result in this snapshot |
| --- | --- |
| How do ratings compare? | TV shows averaged 7.19 and movies averaged 6.23. The median gap was slightly smaller at 7.3 versus 6.4. |
| How did release counts change around 2020? | The catalogue contains 1,745 releases in 2019, 1,326 in 2020 and 1,780 in 2022. Coverage varies by year. |
| How do ratings vary by genre? | Among the ten most common movie genres, Drama had the highest median at 6.6 and Horror the lowest at 5.3. A film can appear in several genres. |
| Do higher budgets predict higher ratings? | In the financial sample, budget had a strong positive correlation with revenue (Pearson r = 0.71) and almost no linear correlation with IMDb rating (r = 0.02). |

The financial analysis covers 11,378 movies with both budget and revenue of at least USD 1,000. Reported revenue exceeded the production budget for 7,288 of them (64.05%). Marketing costs, distribution fees and revenue sharing affect actual profit. The correlations describe associations and cannot establish cause.

See the [five visual analyses](notebook/05_movie_tv_visual_analysis.ipynb) and the [financial queries](sql/04_financials.sql).

## How recommendations work

The [movie model](src/movies/recommender.py) and [TV model](src/tv/tv_recommender.py) rank titles separately. They work without a user account or viewing history.

1. Each model builds a separate TF-IDF representation for each feature, including genre, cast, directors, writers, keywords and overview. The TV model also uses creators.
2. The model scales each feature block and joins the blocks into a sparse matrix. For a selected title, it calculates a scaled dot product against the catalogue. Movies in the same collection receive a 0.15 bonus.
3. The model excludes the selected title and filters candidates by votes and any selected language or country. The minimum vote count is 10% of the selected title’s votes, bounded between 1,000 and 20,000.
4. The app shows up to ten positive scores in descending order. Narrow filters can yield fewer matches.

For example, a film with 80,000 votes sets an 8,000-vote minimum. A film with 500,000 votes sets a 20,000-vote minimum. This rule can exclude relevant niche titles. The [evaluation notebook](notebook/03_recommender_evaluation.ipynb) examines individual similarity scores. It uses row positions from the original snapshot, so check the selected titles after a refresh. Recommendation quality has yet to be measured against user feedback.

## Explore the project

| Area | What to inspect |
| --- | --- |
| [Flask application](app.py) | Catalogue browsing, autocomplete, recommendation filters and episode navigation |
| [Templates](templates) and [JavaScript](static/js/script.js) | Shared Jinja components, keyboard navigation and handling of delayed search responses |
| [Movie](src/movies), [TV](src/tv) and [episode](src/tv/episodes) pipelines | IMDb ingestion, TMDB enrichment, feature preparation and MySQL loading |
| [MySQL schema](sql/01_schema.sql) | 25 tables, with junction tables for relationships such as titles and people |
| [Notebooks](notebook) | IMDb and TMDB exploration, similarity checks, episode coverage and visual analysis |
| [Power BI theme](powerbi/Theme) | Midnight Gold colour palette and report background |

## Reporting

**Power BI.** The report uses 20 model tables, 22 active relationships and 81 measures across five visible pages. Overview separates 62,604 titles from 1,284,723 episode records. Movies and Financials cover genres and production economics. TV & Episodes compares series metadata with individual episode records. Cast & Crew counts people across roles. The [lookup script](src/generate_powerbi_lookups.py) produces language and country mappings.

**Excel.** Power Query prepares movie, TV and financial tables. Ten PivotTables support five charts and three language slicers. The top-ten language ranking stays independent of the movie language slicer. A title selector retrieves a film’s financial details using XLOOKUP. Refreshing the local workbook requires updating its CSV source paths.

The data-filled workbook, Power BI report, source datasets and generated matrices stay local. The setup below rebuilds the Python and MySQL components. The dashboard descriptions document the separate reporting work.

## Run locally

Use Python 3.13 or 3.14, MySQL 8 and a TMDB API key. Run these commands in PowerShell from the repository root. The application needs both a populated database and generated feature files.

### 1. Configure Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Fill in the MySQL credentials and TMDB API key in your local `.env`. The default database name is `movie_recommender_db`. Keep credentials private.

### 2. Prepare data and schema

Download the [IMDb datasets](https://datasets.imdbws.com/) according to their terms. Keep the following files compressed in `data/raw/imdb/`.

```text
title.basics.tsv.gz
title.ratings.tsv.gz
title.crew.tsv.gz
title.principals.tsv.gz
name.basics.tsv.gz
title.akas.tsv.gz
title.episode.tsv.gz
```

Run [01_schema.sql](sql/01_schema.sql) once on a fresh MySQL installation with permission to create the database and tables. Skip schema creation if the tables already exist.

### 3. Build the catalogue

Run the scripts in order for a new build. TMDB enrichment makes external API calls and may take considerable time. Check the output and failed-ID logs before continuing. The loaders expect the tables from step 2. Check existing row counts before retrying a partial load.

```powershell
python src/movies/01_load_movies.py
python src/movies/02_add_crew.py
python src/movies/03_add_cast.py
python src/movies/04_add_names.py
python src/movies/05_build_features.py
python src/movies/06_fetch_tmdb_data.py
python src/movies/07_add_tmdb_features.py
python src/movies/08_prepare_akas.py
python src/movies/09_load_mysql.py

python src/tv/01_load_tv.py
python src/tv/02_add_tv_crew.py
python src/tv/03_add_tv_cast.py
python src/tv/04_add_tv_names.py
python src/tv/05_add_tv_tmdb_features.py
python src/tv/06_build_tv_features.py
python src/tv/load_tv_mysql.py

python src/tv/episodes/01_load_episodes.py
python src/tv/episodes/02_add_episodes_crew.py
python src/tv/episodes/03_add_episodes_cast.py
python src/tv/episodes/04_add_episode_names.py
python src/tv/episodes/05_load_episodes_sql.py
```

Check the loaded records with [data quality](sql/02_data_quality.sql), [catalogue](sql/03_catalog.sql), [financial](sql/04_financials.sql), [episode](sql/05_tv_episodes.sql) and [credit](sql/06_cast_crew.sql) queries. Counts can change as the sources update. The movie and TV samples require at least 1,000 IMDb votes per title.

### 4. Start the app

```powershell
python app.py
```

Open [localhost:5000](http://127.0.0.1:5000/). The first run builds sparse matrices from `imdb_tmdb_combined_features.csv` and `tv_shows_features.csv` in `data/processed/`. Later runs reuse the cache when the data and model configuration match. The Flask debug server is for local development only.

To explore the notebooks, run `python -m jupyterlab` from the project root and open a notebook in the `notebook/` directory.

## Sources and credits

Sandip Dey created this portfolio project using [IMDb non-commercial datasets](https://developer.imdb.com/non-commercial-datasets/) and [TMDB](https://www.themoviedb.org/). Review the providers’ terms before reusing or distributing data or images.

This product uses the TMDB API but is not endorsed or certified by TMDB.
