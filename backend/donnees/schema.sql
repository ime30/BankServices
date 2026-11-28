-- =====================================================================
-- PARTIE E — Programmation déclarative (SQL)
-- On DÉCRIT la structure et les contraintes des données ; le SGBD se
-- charge de les faire respecter (aucun algorithme écrit à la main).
-- Les montants sont stockés en CENTIMES (INTEGER) : aucune erreur d'arrondi.
-- =====================================================================
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS clients (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    nom              TEXT    NOT NULL CHECK (length(trim(nom)) >= 2),
    prenom           TEXT    NOT NULL CHECK (length(trim(prenom)) >= 2),
    email            TEXT    NOT NULL UNIQUE,
    telephone        TEXT,
    adresse          TEXT,
    date_inscription TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS comptes (
    id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    numero                   TEXT    NOT NULL UNIQUE,              -- identifiant unique (règle 2)
    client_id                INTEGER NOT NULL REFERENCES clients(id),  -- un client possède plusieurs comptes (règle 1)
    type                     TEXT    NOT NULL CHECK (type IN ('COURANT', 'EPARGNE')),
    solde_centimes           INTEGER NOT NULL DEFAULT 0,
    decouvert_centimes       INTEGER NOT NULL DEFAULT 0 CHECK (decouvert_centimes >= 0),
    taux_interet             REAL    NOT NULL DEFAULT 0,
    plafond_retrait_centimes INTEGER,
    date_creation            TEXT    NOT NULL,
    CHECK (solde_centimes >= -decouvert_centimes),                  -- règle 4 garantie aussi par le SGBD
    CHECK (type = 'COURANT' OR (solde_centimes >= 0 AND decouvert_centimes = 0))
);

CREATE TABLE IF NOT EXISTS operations (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    compte_id            INTEGER NOT NULL REFERENCES comptes(id),
    type                 TEXT    NOT NULL CHECK (type IN ('DEPOT', 'RETRAIT', 'VIREMENT_EMIS', 'VIREMENT_RECU')),
    montant_centimes     INTEGER NOT NULL CHECK (montant_centimes > 0),   -- règle 3
    solde_apres_centimes INTEGER NOT NULL,
    libelle              TEXT,
    compte_lie_id        INTEGER REFERENCES comptes(id),
    reference            TEXT,
    date_operation       TEXT    NOT NULL,
    CHECK (compte_lie_id IS NULL OR compte_lie_id <> compte_id)          -- règle 5
);

CREATE INDEX IF NOT EXISTS idx_comptes_client     ON comptes(client_id);
CREATE INDEX IF NOT EXISTS idx_operations_compte  ON operations(compte_id, date_operation);
CREATE INDEX IF NOT EXISTS idx_operations_type    ON operations(type);

-- Vue : opérations enrichies (compte, titulaire, compte lié)
CREATE VIEW IF NOT EXISTS v_operations_detail AS
SELECT o.id, o.compte_id, o.type, o.montant_centimes, o.solde_apres_centimes, o.libelle,
       o.compte_lie_id, o.reference, o.date_operation,
       c.numero          AS numero_compte,
       c.type            AS type_compte,
       cl.id             AS client_id,
       cl.prenom || ' ' || cl.nom AS titulaire,
       cli.numero        AS numero_compte_lie
FROM operations o
JOIN comptes c        ON c.id = o.compte_id
JOIN clients cl       ON cl.id = c.client_id
LEFT JOIN comptes cli ON cli.id = o.compte_lie_id;

-- Vue : statistiques mensuelles (agrégation déclarative)
CREATE VIEW IF NOT EXISTS v_stats_mensuelles AS
SELECT compte_id,
       strftime('%Y-%m', date_operation) AS mois,
       SUM(CASE WHEN type = 'DEPOT'         THEN montant_centimes ELSE 0 END) AS depots,
       SUM(CASE WHEN type = 'RETRAIT'       THEN montant_centimes ELSE 0 END) AS retraits,
       SUM(CASE WHEN type = 'VIREMENT_RECU' THEN montant_centimes ELSE 0 END) AS virements_recus,
       SUM(CASE WHEN type = 'VIREMENT_EMIS' THEN montant_centimes ELSE 0 END) AS virements_emis,
       COUNT(*) AS nombre
FROM operations
GROUP BY compte_id, mois;
