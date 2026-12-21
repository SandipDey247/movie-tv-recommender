USE movie_recommender_db;

WITH eligible AS (
    SELECT budget, revenue, (revenue - budget) * 1.00000000 / budget AS roi
    FROM movies
    WHERE budget >= 1000 AND revenue >= 1000
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (ORDER BY roi) AS pos, COUNT(*) OVER () AS n
    FROM eligible
)
SELECT COUNT(*) AS movies, SUM(budget) AS budget, SUM(revenue) AS revenue,
       SUM(revenue - budget) AS gross_surplus,
       ROUND(100 * SUM(revenue - budget) / NULLIF(SUM(budget), 0), 2) AS overall_roi_pct,
       ROUND(100 * AVG(roi), 2) AS average_roi_pct,
       ROUND(100 * AVG(CASE WHEN pos IN (FLOOR((n+1)/2), FLOOR((n+2)/2))
                            THEN roi END), 2) AS median_roi_pct,
       SUM(revenue > budget) AS above_budget,
       SUM(revenue < budget) AS below_budget,
       SUM(revenue = budget) AS equal_budget
FROM ranked;

SELECT primary_title, release_year, budget, revenue,
       ROUND(100 * (revenue - budget) / budget, 2) AS roi_pct
FROM movies
WHERE budget >= 1000 AND revenue >= 1000
ORDER BY roi_pct DESC, imdb_id
LIMIT 20;