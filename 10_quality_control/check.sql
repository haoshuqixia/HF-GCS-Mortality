-- SQLite in-memory validation after the Python extraction. No source DB writes.
WITH mapped AS (
 SELECT *,CASE WHEN first=15 THEN 0 ELSE 1 END + CASE WHEN last=15 THEN 0 ELSE 2 END AS class,
 CASE WHEN expired=1 AND dead>24 AND dead<=672 THEN 1 WHEN expired=0 AND dis<=672 THEN 2 ELSE 0 END AS state
 FROM candidate WHERE admit<24 AND dis>24 AND out>24 AND (dead IS NULL OR dead>24)
 AND hours>=3 AND span>=12
)
SELECT class AS grp,COUNT(*) AS n,SUM(state=1) AS deaths,SUM(state=2) AS discharge,SUM(state=0) AS inpatient,
 SUM(cc) AS cc,SUM(cc*(state=1)) AS cc_deaths,SUM(class<>grp OR state<>event) AS disagreements
FROM mapped GROUP BY class ORDER BY class;
