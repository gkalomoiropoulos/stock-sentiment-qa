WITH case_rows AS (
    SELECT n.id, n.syndication_key, l.tone
    FROM news n JOIN labels l ON l.id = n.id
    WHERE n.split = 'case' AND l.ticker = 'TSLA'
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY syndication_key ORDER BY id) AS copy_number
    FROM case_rows
), stages AS (
    SELECT '1_all_documents' AS stage, tone FROM ranked
    UNION ALL
    SELECT '2_one_per_story' AS stage, tone FROM ranked WHERE copy_number = 1
)
SELECT stage, COUNT(*) AS count,
    SUM((tone = 1)::integer) AS positive, SUM((tone = 0)::integer) AS neutral,
    SUM((tone = -1)::integer) AS negative,
    ROUND(100.0 * AVG(tone), 1) AS net_tone_pct
FROM stages GROUP BY stage ORDER BY stage;
