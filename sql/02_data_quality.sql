USE movie_recommender_db;

SELECT COUNT(*) AS movies,
       SUM(CASE WHEN budget > 0 THEN 1 ELSE 0 END) AS positive_budget,
       SUM(CASE WHEN revenue > 0 THEN 1 ELSE 0 END) AS positive_revenue,
       SUM(CASE WHEN budget > 0 AND revenue > 0 THEN 1 ELSE 0 END) AS both_positive,
       SUM(CASE WHEN budget >= 1000 AND revenue >= 1000 THEN 1 ELSE 0 END) AS eligible
FROM movies;

SELECT imdb_id, primary_title, release_year, budget, revenue
FROM movies
WHERE budget > 0 AND revenue > 0 AND LEAST(budget, revenue) < 1000
ORDER BY budget, revenue, imdb_id;

SELECT m.imdb_id, m.primary_title
FROM movies AS m
LEFT JOIN movie_genres AS mg ON mg.imdb_id = m.imdb_id
WHERE mg.imdb_id IS NULL;

SELECT 'Movie' AS kind, COUNT(*) AS votes_missing_rating
FROM movies WHERE imdb_votes > 0 AND imdb_rating IS NULL
UNION ALL
SELECT 'TV', COUNT(*) FROM tv_shows WHERE imdb_votes > 0 AND imdb_rating IS NULL
UNION ALL
SELECT 'Episode', COUNT(*) FROM episodes WHERE imdb_votes > 0 AND imdb_rating IS NULL;