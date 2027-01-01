DROP TABLE IF EXISTS predictions;
DROP TABLE IF EXISTS labels;
DROP TABLE IF EXISTS news;
DROP TABLE IF EXISTS prices;
CREATE TABLE news (
    id TEXT PRIMARY KEY, split TEXT NOT NULL, date DATE,
    published_at TIMESTAMP WITH TIME ZONE, timestamp_type TEXT NOT NULL, source TEXT NOT NULL,
    topic TEXT NOT NULL, headline TEXT NOT NULL, syndication_key TEXT NOT NULL, url TEXT NOT NULL
);
CREATE TABLE labels (
    id TEXT REFERENCES news(id), ticker TEXT, tone INTEGER CHECK(tone BETWEEN -1 AND 1),
    PRIMARY KEY (id, ticker)
);
CREATE TABLE predictions (
    id TEXT REFERENCES news(id), model TEXT, ticker TEXT, tone INTEGER CHECK(tone BETWEEN -1 AND 1),
    PRIMARY KEY (id, model, ticker)
);
CREATE TABLE prices (
    date DATE PRIMARY KEY, open DOUBLE PRECISION, high DOUBLE PRECISION,
    low DOUBLE PRECISION, close DOUBLE PRECISION, source_url TEXT NOT NULL
);
