-- Metadata / audit log: one row per EUROSTAT dataset we load
CREATE TABLE IF NOT EXISTS datasets (
    dataset_code  TEXT PRIMARY KEY,
    title         TEXT NOT NULL,
    updated       TEXT,
    fetched_at    TEXT NOT NULL,
    n_rows        INTEGER
);

-- Lookup: human-readable labels for every dimension code
CREATE TABLE IF NOT EXISTS dimension_labels (
    dataset_code  TEXT NOT NULL,
    dimension     TEXT NOT NULL,
    code          TEXT NOT NULL,
    label         TEXT,
    PRIMARY KEY (dataset_code, dimension, code)
);

-- Lookup: meaning of EUROSTAT status flags (e.g. e = estimated, c = confidential)
CREATE TABLE IF NOT EXISTS status_labels (
    flag   TEXT PRIMARY KEY,
    label  TEXT
);

-- Facts: pesticide sales (aei_fm_salpest09), kg of active substance
CREATE TABLE IF NOT EXISTS fact_pesticide_sales (
    pesticid     TEXT    NOT NULL,
    unit         TEXT    NOT NULL,
    geo          TEXT    NOT NULL,
    year         INTEGER NOT NULL,
    value        REAL,
    status_flag  TEXT,
    PRIMARY KEY (pesticid, unit, geo, year)
);

-- Facts: crop production (apro_cpsh1), area in 1000 ha / production in 1000 t
CREATE TABLE IF NOT EXISTS fact_crop_production (
    crops        TEXT    NOT NULL,
    strucpro     TEXT    NOT NULL,
    geo          TEXT    NOT NULL,
    year         INTEGER NOT NULL,
    value        REAL,
    status_flag  TEXT,
    PRIMARY KEY (crops, strucpro, geo, year)
);

-- Facts: Harmonised Risk Indicator 1 (aei_hri), index 2011-2013 = 100
CREATE TABLE IF NOT EXISTS fact_hri (
    subst_cat    TEXT    NOT NULL,
    unit         TEXT    NOT NULL,
    geo          TEXT    NOT NULL,
    year         INTEGER NOT NULL,
    value        REAL,
    status_flag  TEXT,
    PRIMARY KEY (subst_cat, unit, geo, year)
);
-- Facts: pesticide use by crop (aei_pestuse), kg of active substance / ha treated
CREATE TABLE IF NOT EXISTS fact_pesticide_use (
    crops        TEXT    NOT NULL,
    pesticid     TEXT    NOT NULL,
    unit         TEXT    NOT NULL,
    geo          TEXT    NOT NULL,
    year         INTEGER NOT NULL,
    value        REAL,
    status_flag  TEXT,
    PRIMARY KEY (crops, pesticid, unit, geo, year)
);
