WITH models(model) AS (VALUES ('baseline'), ('context')),
splits AS (
    SELECT split, COUNT(*) AS documents FROM news GROUP BY split
), gold AS (
    SELECT n.split, COUNT(*) AS gold_mentions
    FROM labels l JOIN news n ON n.id = l.id GROUP BY n.split
), scored AS (
    SELECT n.split, p.model, COUNT(*) AS predictions,
           COUNT(l.id) AS correct_tickers,
           SUM(CASE WHEN l.tone = p.tone THEN 1 ELSE 0 END) AS correct_joint
    FROM predictions p JOIN news n ON n.id = p.id
    LEFT JOIN labels l ON l.id = p.id AND l.ticker = p.ticker
    GROUP BY n.split, p.model
)
SELECT s.split, m.model, s.documents, g.gold_mentions, COALESCE(c.predictions, 0) AS predictions,
    COALESCE(c.correct_tickers, 0) AS correct_tickers, COALESCE(c.correct_joint, 0) AS correct_joint,
    ROUND(100.0 * COALESCE(c.correct_tickers, 0) / NULLIF(c.predictions, 0), 1) AS ticker_precision_pct,
    ROUND(100.0 * COALESCE(c.correct_tickers, 0) / NULLIF(g.gold_mentions, 0), 1) AS ticker_recall_pct,
    ROUND(100.0 * c.correct_joint / NULLIF(c.correct_tickers, 0), 1) AS matched_tone_accuracy_pct,
    ROUND(100.0 * COALESCE(c.correct_joint, 0) / NULLIF(g.gold_mentions, 0), 1) AS joint_recall_pct
FROM splits s CROSS JOIN models m
LEFT JOIN gold g ON g.split = s.split
LEFT JOIN scored c ON c.split = s.split AND c.model = m.model
ORDER BY s.split, m.model;
