USE movie_recommender_db;

WITH credits AS (
    SELECT person_id, role, 'Movie' AS kind FROM movie_persons
    UNION ALL
    SELECT person_id, role, 'TV' FROM tv_persons
)
SELECT COALESCE(role, 'All roles') AS credit_role,
       COUNT(DISTINCT CASE WHEN kind = 'Movie' THEN person_id END) AS movie_people,
       COUNT(DISTINCT CASE WHEN kind = 'TV' THEN person_id END) AS tv_people,
       COUNT(DISTINCT person_id) AS unique_people
FROM credits
GROUP BY role WITH ROLLUP;

WITH titles AS (
    SELECT person_id, imdb_id FROM movie_persons
    UNION
    SELECT person_id, imdb_id FROM tv_persons
), leaders AS (
    SELECT person_id, COUNT(*) AS title_count
    FROM titles GROUP BY person_id
    ORDER BY title_count DESC, person_id
    LIMIT 20
)
SELECT l.person_id, p.person_name, l.title_count
FROM leaders AS l
JOIN persons AS p ON p.person_id = l.person_id
ORDER BY l.title_count DESC, l.person_id;