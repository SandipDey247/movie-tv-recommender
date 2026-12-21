USE movie_recommender_db;

SELECT COALESCE(NULLIF(TRIM(status), ''), 'Unknown') AS show_status, COUNT(*) AS shows
FROM tv_shows
GROUP BY show_status
ORDER BY shows DESC;

WITH recorded AS (
    SELECT tv_id, COUNT(*) AS episode_rows
    FROM episodes GROUP BY tv_id
)
SELECT COUNT(*) AS shows, COUNT(r.tv_id) AS with_episodes,
       COUNT(*) - COUNT(r.tv_id) AS without_episodes,
       ROUND(100 * COUNT(r.tv_id) / NULLIF(COUNT(*), 0), 2) AS coverage_pct,
       SUM(r.episode_rows) AS recorded_episodes,
       SUM(t.number_of_episodes) AS reported_episodes,
       SUM(t.number_of_episodes IS NULL) AS unknown_reported_counts,
       SUM(r.episode_rows) - SUM(t.number_of_episodes) AS recorded_minus_reported
FROM tv_shows AS t
LEFT JOIN recorded AS r ON r.tv_id = t.imdb_id;

WITH recorded AS (
    SELECT tv_id, COUNT(*) AS episode_rows
    FROM episodes GROUP BY tv_id
)
SELECT t.imdb_id, t.primary_title, t.number_of_episodes AS reported,
       COALESCE(r.episode_rows, 0) AS recorded,
       COALESCE(r.episode_rows, 0) - CAST(t.number_of_episodes AS SIGNED) AS difference
FROM tv_shows AS t
LEFT JOIN recorded AS r ON r.tv_id = t.imdb_id
WHERE t.number_of_episodes IS NOT NULL
  AND COALESCE(r.episode_rows, 0) <> t.number_of_episodes
ORDER BY ABS(difference) DESC, t.imdb_id
LIMIT 20;