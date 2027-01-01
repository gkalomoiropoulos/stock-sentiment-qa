import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

from analyze import build, read_tsv


class PipelineTest(unittest.TestCase):
    def test_postgresql_pipeline(self):
        database_url = os.environ.get("DATABASE_URL")
        if not database_url:
            self.fail("Set DATABASE_URL to a PostgreSQL test database.")

        schema = "sentiment_test_" + uuid4().hex
        name = sql.Identifier(schema)
        test_url = make_conninfo(database_url, options=f"-c search_path={schema}")
        with psycopg.connect(database_url, autocommit=True) as db, TemporaryDirectory() as directory:
            db.execute(sql.SQL("CREATE SCHEMA {}").format(name))
            try:
                out = Path(directory)
                with patch.dict(os.environ, {"DATABASE_URL": test_url}):
                    build(out)

                rows = {row["model"]: row for row in read_tsv(out / "metrics.tsv")
                        if row["split"] == "evaluation"}
                expected = {
                    "baseline": {"ticker precision": (33, 35), "ticker recall": (33, 36),
                                 "tone accuracy": (28, 33)},
                    "context": {"ticker precision": (36, 36), "ticker recall": (36, 36),
                                "tone accuracy": (31, 36)},
                }
                self.assertEqual(set(rows), set(expected))
                for model, expected_ratios in expected.items():
                    row = rows[model]
                    correct = int(row["correct_tickers"])
                    actual = {
                        "ticker precision": (correct, int(row["predictions"])),
                        "ticker recall": (correct, int(row["gold_mentions"])),
                        "tone accuracy": (int(row["correct_joint"]), correct),
                    }
                    for metric, ratio in expected_ratios.items():
                        pair = actual[metric]
                        self.assertEqual(
                            pair, ratio,
                            f"{model} {metric}: expected {ratio[0]}/{ratio[1]}, got {pair[0]}/{pair[1]}",
                        )

                case = read_tsv(out / "case_summary.tsv")
                self.assertEqual(
                    [(row["stage"], row["count"], row["net_tone_pct"]) for row in case],
                    [("1_all_documents", "9", "-77.8"), ("2_one_per_story", "6", "-66.7")],
                )
                review = read_tsv(out / "SentimentQA_review.tsv")
                self.assertEqual(len(review), 79)
                self.assertEqual(sum(row["split"] == "case" for row in review), 9)
            finally:
                db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(name))
