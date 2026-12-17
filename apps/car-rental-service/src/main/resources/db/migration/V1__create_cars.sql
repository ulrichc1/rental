CREATE TABLE cars (
    plate    VARCHAR(16)  PRIMARY KEY,
    brand    VARCHAR(64)  NOT NULL,
    category VARCHAR(16)  NOT NULL CHECK (category IN ('economy', 'standard', 'premium')),
    rented   BOOLEAN      NOT NULL DEFAULT FALSE,
    version  BIGINT       NOT NULL DEFAULT 0
);
