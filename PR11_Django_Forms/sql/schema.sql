DROP TABLE IF EXISTS fertilizer_flowers;
DROP TABLE IF EXISTS fertilizers;
DROP TABLE IF EXISTS flowers;

CREATE TABLE flowers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    color TEXT NOT NULL
);

CREATE TABLE fertilizers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    season TEXT NOT NULL,
    dosage TEXT NOT NULL,
    effect TEXT NOT NULL,
    price INTEGER NOT NULL
);

CREATE TABLE fertilizer_flowers (
    fertilizer_id INTEGER NOT NULL,
    flower_id INTEGER NOT NULL,
    PRIMARY KEY (fertilizer_id, flower_id),
    FOREIGN KEY (fertilizer_id) REFERENCES fertilizers(id),
    FOREIGN KEY (flower_id) REFERENCES flowers(id)
);
