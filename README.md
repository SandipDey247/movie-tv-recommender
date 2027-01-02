# Movie & TV Recommendation and Analytics Platform

A full-stack movie and television recommendation platform built using Python, Flask, SQL, IMDb and TMDB datasets. The project combines content-based recommendation systems, relational database engineering, web application development and business intelligence.

**Live Demo:** [Movie & TV Recommendation Platform](https://movie-tv-recommender-65j1.onrender.com)

**GitHub Repository:** [SandipDey247/movie-tv-recommender](https://github.com/SandipDey247/movie-tv-recommender)

---

## Project Overview

The platform provides a searchable catalogue of:

- **49,570 movies**
- **13,034 TV shows**
- **1,284,723 TV episodes**

Users can explore movie and TV show details, discover similar titles through content-based recommendations, filter results by language and country, and browse TV seasons and individual episodes.

The project also includes a separate analytical component using Python, SQL, Excel and Power BI to explore ratings, genres, production budgets, revenue, TV content and cast-and-crew information.

## Live Application & Deployment

The Flask application is deployed on **Render**, with the relational database hosted on **TiDB Cloud**.

### Deployment Architecture

```text
             User / Web Browser
                     |
                     v
             Render (Flask App)
                     |
              Gunicorn Server
                     |
                     v
              SQLAlchemy
                     |
              Secure Connection
                     |
                     v
              TiDB Cloud
           (MySQL-compatible DB)
                     |
              25 Database Tables
```

**Deployment components:**

| Component | Technology |
|---|---|
| Application hosting | Render |
| Web framework | Flask |
| Production server | Gunicorn |
| Cloud database | TiDB Cloud |
| Database connectivity | SQLAlchemy |
| Database protocol | MySQL-compatible |
| Secure connection | SSL |

The application uses environment variables for database credentials and connection configuration. Sensitive credentials are not stored in the repository.

**Note:** The free Render service may enter sleep mode after inactivity, so the first request after a period of inactivity can take longer to respond.

## Application Features

### 1. Movie Recommendations

- Content-based movie recommendations.
- Explore up to ten similar movies.
- Separate movie recommendation model.
- Similarity ranking based on multiple movie attributes.
- Collection-based recommendation bonus.

### 2. TV Show Recommendations

- Independent TV show recommendation model.
- Similarity-based recommendations.
- TV metadata, genres, keywords, creators and cast.
- Season and episode navigation.

### 3. Search and Discovery

- Movie and TV catalogue browsing.
- Search autocomplete.
- Search result navigation.
- Individual movie and TV detail pages.
- Language and country filters.
- Episode-level information.

## Recommendation Methodology

The project implements separate content-based recommendation systems for movies and TV shows.

### Feature Engineering

The models use TF-IDF representations of multiple content attributes.

**Movie features:**
- Genres
- Directors
- Writers
- Cast
- Keywords
- Overview

**TV show features:**
- Genres
- Creators
- Directors
- Writers
- Cast
- Keywords
- Overview

### Recommendation Process

1. Individual feature groups are converted into TF-IDF representations.
2. Feature matrices are scaled and combined into sparse matrices.
3. Similarity scores are calculated using dot products.
4. The selected title is excluded from its recommendation results.
5. Candidate titles are filtered using vote thresholds and optional language and country filters.
6. The highest-scoring positive matches are returned.

Movies belonging to the same collection receive an additional recommendation score.

The models operate independently without requiring user accounts, viewing history or collaborative filtering.

Recommendation quality has been examined through individual examples and similarity-score analysis; a formal user-feedback evaluation has not yet been conducted.

## Database Engineering

The project uses a relational MySQL-compatible database containing 25 tables.

The database connects movies, TV shows, episodes, genres, keywords, people, production companies, networks and other metadata.

**Database highlights:**

- Relational database design.
- Primary and foreign key relationships.
- Many-to-many relationships through junction tables.
- Movie, TV and episode data management.
- Cast and crew role management.
- Data loading and validation.
- SQL queries for catalogue and financial analysis.

The database is hosted on TiDB Cloud for the deployed application.

See the [database schema](sql/01_schema.sql) and the MySQL documentation in the `sql` directory.

## Data Engineering Pipeline

The project combines IMDb datasets and TMDB API data.

### Data Sources

- [IMDb Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/)
- [The Movie Database (TMDB)](https://www.themoviedb.org/)

### Processing Workflow

1. Extract movie, TV show and episode information from IMDb datasets.
2. Process ratings, genres, crew and principal cast information.
3. Enrich records using TMDB metadata.
4. Prepare keywords and additional title information.
5. Generate recommendation feature datasets.
6. Load processed records into the relational database.
7. Validate loaded data using SQL queries.

Python scripts are organized into separate movie, TV and episode processing pipelines.

## Data Analysis & Business Intelligence

The project also includes analytical work using Python notebooks, Excel and Power BI.

### Power BI

The Power BI report explores:

- Overall movie and TV catalogue statistics.
- IMDb ratings and weighted ratings.
- Genre distribution.
- Movie production budgets and revenue.
- Movie financial performance and ROI.
- TV shows and episode-level statistics.
- Cast and crew information.

### Excel

Excel analysis includes:

- Power Query data preparation.
- PivotTables and PivotCharts.
- Language-based analysis.
- Movie financial analysis.
- Interactive slicers.
- XLOOKUP-based movie financial information retrieval.

### Python Analysis

Jupyter notebooks cover:

- Data exploration and cleaning.
- Feature engineering.
- Recommendation development.
- Similarity-score analysis.
- Movie and TV data visualization.

The data-filled Excel workbook, Power BI report and original datasets are maintained separately rather than publishing private or oversized data files in the repository.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Backend | Flask |
| Frontend | HTML, CSS, JavaScript, Bootstrap |
| Database | MySQL, TiDB Cloud |
| Database connectivity | SQLAlchemy |
| Machine Learning | Scikit-learn, TF-IDF |
| Data Processing | Pandas, NumPy, SciPy |
| Data Analysis | Jupyter Notebook |
| Business Intelligence | Power BI, Excel |
| Data Sources | IMDb, TMDB API |
| Deployment | Render, Gunicorn |
| Version Control | Git, GitHub |

## Project Structure

```text
movie-tv-recommender/
│
├── app.py
├── requirements.txt
├── .env.example
├── README.md
│
├── src/
│   ├── movies/
│   ├── tv/
│   │   └── episodes/
│   └── generate_powerbi_lookups.py
│
├── sql/
│   ├── README.md
│   ├── 01_schema.sql
│   ├── 02_data_quality.sql
│   ├── 03_catalog.sql
│   ├── 04_financials.sql
│   ├── 05_tv_episodes.sql
│   └── 06_cast_crew.sql
│
├── templates/
├── static/
│
├── notebook/
│
├── data/
│   ├── raw/
│   └── processed/
│
└── powerbi/
    └── Theme/
```

## Running the Project Locally

### Prerequisites

- Python 3.13 or 3.14
- MySQL 8
- TMDB API key
- Git

### 1. Clone the repository

```bash
git clone https://github.com/SandipDey247/movie-tv-recommender.git

cd movie-tv-recommender
```

### 2. Create a virtual environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using `.env.example`.

Configure the required database connection settings and TMDB API key.

Never commit your actual `.env` file or database credentials.

### 5. Prepare the database and datasets

Download the required IMDb datasets and follow the processing scripts in the `src/movies`, `src/tv` and `src/tv/episodes` directories.

Create the database schema using:

```sql
sql/01_schema.sql
```

Run the corresponding data-processing and loading scripts in their documented order.

### 6. Start the application

```bash
python app.py
```

Open:

http://127.0.0.1:5000/

The application requires the populated database and processed movie and TV feature CSV files.

## Project Limitations

- Recommendations are based on content similarity rather than user behaviour.
- The vote-based filtering threshold can exclude relevant niche titles.
- Recommendation quality has not yet been evaluated through a formal user-feedback study.
- Financial analysis uses reported production budgets and revenues, not complete profitability figures.
- IMDb and TMDB data coverage can vary between titles and release years.
- **Alternative titles:** Alternative movie titles are available through IMDb's alternative title data. Equivalent alternative title coverage is not currently implemented for TV series or individual episodes.

## Sources & Attribution

This project was independently developed using publicly available IMDb non-commercial datasets and TMDB API data.

- [IMDb Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/)
- [TMDB](https://www.themoviedb.org/)
- [TMDB API Documentation](https://developer.themoviedb.org/docs)

This product uses the TMDB API but is not endorsed or certified by TMDB.

All third-party datasets, trademarks and images remain subject to their respective providers' terms and conditions.

---

**Developed by Sandip Dey**

GitHub: [SandipDey247](https://github.com/SandipDey247)