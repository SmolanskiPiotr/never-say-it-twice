-- Applied in file-name order.
CREATE TABLE books (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    author     TEXT NOT NULL,
    added_utc  TIMESTAMP NOT NULL
);
