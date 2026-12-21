USE movie_recommender_db;

WITH totals AS (
    SELECT (SELECT COUNT(*) FROM movies) AS movies,
           (SELECT COUNT(*) FROM tv_shows) AS shows,
           (SELECT COUNT(*) FROM episodes) AS episodes
)
SELECT movies + shows AS titles, movies, shows, episodes FROM totals;

WITH credits AS (
    SELECT 'Movie' AS kind, mg.genre_id, m.imdb_id, m.imdb_rating, m.imdb_votes
    FROM movies AS m
    JOIN movie_genres AS mg ON mg.imdb_id = m.imdb_id
    UNION ALL
    SELECT 'TV', tg.genre_id, t.imdb_id, t.imdb_rating, t.imdb_votes
    FROM tv_shows AS t
    JOIN tv_genres AS tg ON tg.imdb_id = t.imdb_id
)
SELECT c.kind, g.genre_name, COUNT(DISTINCT c.imdb_id) AS titles,
       ROUND(AVG(c.imdb_rating), 2) AS average_rating,
       SUM(c.imdb_votes) AS votes,
       ROUND(SUM(c.imdb_rating * c.imdb_votes) /
             NULLIF(SUM(CASE WHEN c.imdb_rating IS NOT NULL THEN c.imdb_votes END), 0), 2)
             AS weighted_rating
FROM credits AS c
JOIN genres AS g ON g.genre_id = c.genre_id
GROUP BY c.kind, g.genre_id, g.genre_name
ORDER BY c.kind, g.genre_name;

WITH titles AS (
    SELECT original_language, 'Movie' AS kind FROM movies
    UNION ALL
    SELECT original_language, 'TV' FROM tv_shows
)
SELECT original_language, SUM(kind = 'Movie') AS movies, SUM(kind = 'TV') AS shows,
       COUNT(*) AS titles
FROM titles
GROUP BY original_language
ORDER BY titles DESC, original_language;

WITH locations AS (
    SELECT country_code, 'Movie' AS kind FROM movie_countries
    UNION ALL
    SELECT country_code, 'TV' FROM tv_countries
)
SELECT country_code, SUM(kind = 'Movie') AS movies, SUM(kind = 'TV') AS shows,
       COUNT(*) AS titles
FROM locations
GROUP BY country_code
ORDER BY titles DESC, country_code;

SELECT p.company_name, COUNT(*) AS movies, ROUND(AVG(m.imdb_rating), 2) AS average_rating
FROM production_companies AS p
JOIN movie_companies AS mc ON mc.company_id = p.company_id
JOIN movies AS m ON m.imdb_id = mc.imdb_id
GROUP BY p.company_id, p.company_name
ORDER BY movies DESC, p.company_name
LIMIT 20;