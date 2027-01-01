"""Reproduce the news QA evaluation and prepare a review file for MT5."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime
import os
from pathlib import Path
import re

import psycopg

ROOT = Path(__file__).resolve().parent
CUTOFF = date(2026, 3, 1)
CASE_DATE = "2026-01-02"
SCORES = {"+": 1, "0": 0, "-": -1}
NAMES = {"AAPL": r"apple", "NVDA": r"nvidia", "TSLA": r"tesla"}
ALIASES = {"AAPL": r"macbook|iphone|ipad", "NVDA": r"geforce", "TSLA": r"cybertruck"}
EXCLUSIONS = {"AAPL": r"orchard|harvest|bushels|crop", "TSLA": r"coil|nikola tesla"}
POSITIVE = r"record|grow\w*|strong\w*|higher|double\w*|gains?|rises?|up\s+\d"
NEGATIVE = r"fall\w*|declin\w*|lose\w*|miss\w*|cut\w*|weaker|charge|restrict\w*|slide\w*"
CONTEXT_NEGATIVE = r"violat\w*|fails? to|los[est]+|smaller buyback|new tariff costs|retreat\w*"
CONTEXT_POSITIVE = r"\b(?:revenue|sales|earnings)\b.{0,30}\b(?:up|rise\w*|double\w*)\b"


def read_tsv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def write_tsv(path, columns, rows, encoding="utf-8"):
    with path.open("w", newline="", encoding=encoding) as file:
        writer = csv.writer(file, delimiter="\t", quoting=csv.QUOTE_NONE)
        writer.writerow(columns)
        writer.writerows(rows)


def labels_from(raw):
    if raw == "NONE":
        return {}
    pairs = {item[:-1]: SCORES[item[-1]] for item in raw.split(",")}
    if not pairs.keys() <= NAMES.keys():
        raise ValueError(f"Unknown symbol in labels: {raw}")
    return pairs


def assign_split(row):
    if row["date"] == CASE_DATE and row["syndication_key"]:
        return "case"
    if not row["date"] or date.fromisoformat(row["date"]) >= CUTOFF:
        return "evaluation"
    return "development"


def sentiment(text, context):
    negative = NEGATIVE + ("|" + CONTEXT_NEGATIVE if context else "")
    if context and re.search(CONTEXT_POSITIVE, text, re.I):
        text += " higher"
    if context:
        text = re.split(r"\b(?:despite|although)\b", text, maxsplit=1, flags=re.I)[0]
    positives = len(re.findall(rf"\b(?:{POSITIVE})\b", text, re.I))
    negatives = len(re.findall(rf"\b(?:{negative})\b", text, re.I))
    return (positives > negatives) - (negatives > positives)


def predict(text, context):
    candidates = []
    for ticker, name in NAMES.items():
        terms = f"{ticker}|{name}"
        if context:
            terms += "|" + ALIASES[ticker]
        match = re.search(rf"\b(?:{terms})\b", text, re.I)
        excluded = EXCLUSIONS.get(ticker)
        if match and not (context and excluded and re.search(rf"\b(?:{excluded})\b", text, re.I)):
            candidates.append((match.start(), match.end(), ticker))
    candidates.sort()
    if not context:
        return {candidates[0][2]: sentiment(text, False)} if candidates else {}
    if len(candidates) == 1:
        return {candidates[0][2]: sentiment(text, True)}
    result = {}
    for index, (start, end, ticker) in enumerate(candidates):
        if index + 1 < len(candidates):
            end = candidates[index + 1][0]
        else:
            end = len(text)
        result[ticker] = sentiment(text[start:end], True)
    return result


def display(values):
    words = {-1: "negative", 0: "neutral", 1: "positive"}
    return ", ".join(f"{key} {words[value]}" for key, value in values.items()) or "No tracked ticker"


def build(out):
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise SystemExit("Set DATABASE_URL before running this script.")
    out.mkdir(parents=True, exist_ok=True)
    records = read_tsv(ROOT / "data/news.tsv")
    prices = read_tsv(ROOT / "data/tsla_prices.tsv")
    syndication_counts = Counter(row["syndication_key"] for row in records if row["syndication_key"])
    ids = {row["id"] for row in records}
    if len(ids) != len(records) or len({row["url"] for row in records}) != len(records):
        raise ValueError("News IDs and source URLs must be unique.")
    with psycopg.connect(database_url) as db, db.cursor() as cursor:
        cursor.execute((ROOT / "schema.sql").read_text(encoding="utf-8"))
        review = []
        for row in records:
            publication_date = date.fromisoformat(row["date"]) if row["date"] else None
            timestamp = None
            if row["published_at"]:
                timestamp = datetime.fromisoformat(row["published_at"])
                if timestamp.utcoffset() is None or timestamp.date() != publication_date:
                    raise ValueError(f"Invalid event timestamp: {row['id']}")
            split = assign_split(row)
            gold = labels_from(row["labels"])
            baseline = predict(row["headline"], False)
            contextual = predict(row["headline"], True)
            cursor.execute(
                "INSERT INTO news VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (row["id"], split, publication_date, timestamp, row["timestamp_type"],
                 row["source"], row["topic"], row["headline"], row["syndication_key"], row["url"]),
            )
            cursor.executemany(
                "INSERT INTO labels VALUES (%s, %s, %s)",
                ((row["id"], ticker, tone) for ticker, tone in gold.items()),
            )
            for model, result in (("baseline", baseline), ("context", contextual)):
                cursor.executemany(
                    "INSERT INTO predictions VALUES (%s, %s, %s, %s)",
                    ((row["id"], model, ticker, tone) for ticker, tone in result.items()),
                )
            issue = "OK" if gold == contextual else "Review contextual prediction"
            if gold != baseline and gold == contextual:
                issue = "Context corrected the baseline"
            elif gold == baseline and gold != contextual:
                issue = "Context introduced a mismatch"
            if syndication_counts[row["syndication_key"]] > 1:
                issue = "Syndicated story" if issue == "OK" else issue + " / syndicated story"
            review.append((row["id"], split, row["date"] or "Unknown date", row["source"],
                           row["headline"], display(gold), display(baseline), display(contextual),
                           issue, row["syndication_key"] or "NONE", row["url"]))
        cursor.executemany(
            "INSERT INTO prices VALUES (%s, %s, %s, %s, %s, %s)",
            ((date.fromisoformat(row["date"]), float(row["open"]), float(row["high"]),
              float(row["low"]), float(row["close"]), row["source_url"]) for row in prices),
        )
        for query, file in (("metrics.sql", "metrics.tsv"), ("case.sql", "case_summary.tsv")):
            cursor.execute((ROOT / query).read_text(encoding="utf-8"))
            write_tsv(out / file, [field.name for field in cursor.description], cursor)
    write_tsv(out / "SentimentQA_review.tsv",
              ("id", "split", "date", "source", "headline", "reference",
               "baseline", "context", "issue", "syndication_key", "url"), review, "ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    build(parser.parse_args().out)
