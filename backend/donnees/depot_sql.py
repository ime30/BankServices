"""
Accès aux données — requêtes SQL déclaratives (Partie E).

Chaque requête décrit QUEL résultat on veut (SELECT ... WHERE ... GROUP BY ...)
et non comment le calculer : le moteur SQLite choisit lui-même la stratégie.
La méthode transaction() garantit l'atomicité (BEGIN / COMMIT / ROLLBACK).
"""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CHEMIN_SCHEMA = Path(__file__).with_name("schema.sql")
CHEMIN_BASE_DEFAUT = RACINE / "data" / "bankservices.db"


def chemin_base():
    return Path(os.environ.get("BANKSERVICES_DB", CHEMIN_BASE_DEFAUT))


def ouvrir_connexion(chemin=None):
    chemin = Path(chemin) if chemin else chemin_base()
    if str(chemin) != ":memory:":
        chemin.parent.mkdir(parents=True, exist_ok=True)
    connexion = sqlite3.connect(str(chemin), isolation_level=None, check_same_thread=False, timeout=10)
    connexion.row_factory = sqlite3.Row
    connexion.execute("PRAGMA foreign_keys = ON")
    connexion.executescript(CHEMIN_SCHEMA.read_text(encoding="utf-8"))
    return connexion


class DepotSQL:
    def __init__(self, connexion):
        self._cx = connexion
        self._profondeur = 0

    def fermer(self):
        self._cx.close()

    # ----------------------------------------------------------- atomicité
    @contextmanager
    def transaction(self):
        """Tout ou rien : si une instruction échoue, tout est annulé (ROLLBACK)."""
        externe = self._profondeur == 0
        if externe:
            self._cx.execute("BEGIN IMMEDIATE")
        self._profondeur += 1
        try:
            yield
        except BaseException:
            self._profondeur -= 1
            if externe:
                self._cx.execute("ROLLBACK")
            raise
        else:
            self._profondeur -= 1
            if externe:
                self._cx.execute("COMMIT")

    def _un(self, sql, params=()):
        ligne = self._cx.execute(sql, params).fetchone()
        return dict(ligne) if ligne else None

    def _tous(self, sql, params=()):
        return [dict(l) for l in self._cx.execute(sql, params).fetchall()]

    # ------------------------------------------------------------- clients
    def inserer_client(self, c):
        cur = self._cx.execute(
            "INSERT INTO clients (nom, prenom, email, telephone, adresse, date_inscription) VALUES (?, ?, ?, ?, ?, ?)",
            (c.nom, c.prenom, c.email, c.telephone, c.adresse, c.date_inscription))
        return cur.lastrowid

    def maj_client(self, c):
        self._cx.execute("UPDATE clients SET nom = ?, prenom = ?, email = ?, telephone = ?, adresse = ? WHERE id = ?",
                         (c.nom, c.prenom, c.email, c.telephone, c.adresse, c.id))

    def client_par_id(self, client_id):
        return self._un("SELECT * FROM clients WHERE id = ?", (client_id,))

    def rechercher_clients(self, terme=None):
        """Liste/recherche des clients avec nombre de comptes et solde total (agrégats SQL)."""
        sql = """
            SELECT cl.*, COUNT(c.id) AS nombre_comptes, COALESCE(SUM(c.solde_centimes), 0) AS solde_total_centimes
            FROM clients cl
            LEFT JOIN comptes c ON c.client_id = cl.id
            WHERE (:terme IS NULL
                   OR cl.nom LIKE :motif OR cl.prenom LIKE :motif OR cl.email LIKE :motif
                   OR cl.telephone LIKE :motif OR (cl.prenom || ' ' || cl.nom) LIKE :motif
                   OR (cl.nom || ' ' || cl.prenom) LIKE :motif
                   OR CAST(cl.id AS TEXT) = :terme
                   OR EXISTS (SELECT 1 FROM comptes x WHERE x.client_id = cl.id AND x.numero LIKE :motif))
            GROUP BY cl.id
            ORDER BY cl.nom, cl.prenom"""
        terme = (terme or "").strip() or None
        return self._tous(sql, {"terme": terme, "motif": f"%{terme}%" if terme else None})

    # ------------------------------------------------------------- comptes
    def prochain_numero(self, prefixe):
        suivant = self._un("SELECT COALESCE(MAX(id), 0) + 1 AS n FROM comptes")["n"]
        return f"{prefixe}-{suivant:06d}"

    def inserer_compte(self, compte, solde_centimes, decouvert_centimes, taux, plafond_centimes):
        numero = self.prochain_numero(compte.PREFIXE)
        cur = self._cx.execute(
            """INSERT INTO comptes (numero, client_id, type, solde_centimes, decouvert_centimes,
                                    taux_interet, plafond_retrait_centimes, date_creation)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (numero, compte.client_id, compte.type_compte, solde_centimes, decouvert_centimes,
             taux, plafond_centimes, compte.date_creation))
        return cur.lastrowid, numero

    def compte_par_id(self, compte_id):
        return self._un("SELECT * FROM comptes WHERE id = ?", (compte_id,))

    def compte_par_numero(self, numero):
        return self._un("SELECT * FROM comptes WHERE numero = ?", (numero,))

    def lister_comptes(self, client_id=None, type_compte=None, terme=None):
        terme = (terme or "").strip() or None
        return self._tous("""
            SELECT c.*, cl.prenom || ' ' || cl.nom AS titulaire,
                   (SELECT COUNT(*) FROM operations o WHERE o.compte_id = c.id) AS nombre_operations
            FROM comptes c JOIN clients cl ON cl.id = c.client_id
            WHERE (:client_id IS NULL OR c.client_id = :client_id)
              AND (:type IS NULL OR c.type = :type)
              AND (:terme IS NULL OR c.numero LIKE :motif OR cl.nom LIKE :motif OR cl.prenom LIKE :motif)
            ORDER BY c.id""",
            {"client_id": client_id, "type": type_compte, "terme": terme, "motif": f"%{terme}%" if terme else None})

    def maj_solde(self, compte_id, solde_centimes):
        self._cx.execute("UPDATE comptes SET solde_centimes = ? WHERE id = ?", (solde_centimes, compte_id))

    def maj_titulaire(self, compte_id, client_id):
        self._cx.execute("UPDATE comptes SET client_id = ? WHERE id = ?", (client_id, compte_id))

    # ---------------------------------------------------------- opérations
    def inserer_operation(self, t, montant_centimes, solde_apres_centimes):
        cur = self._cx.execute(
            """INSERT INTO operations (compte_id, type, montant_centimes, solde_apres_centimes, libelle,
                                       compte_lie_id, reference, date_operation)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (t.compte_id, t.type.value, montant_centimes, solde_apres_centimes, t.libelle,
             t.compte_lie_id, t.reference, t.date.strftime("%Y-%m-%d %H:%M:%S")))
        return cur.lastrowid

    def operations(self, compte_id=None, type_operation=None, date_debut=None, date_fin=None,
                   client_id=None, limite=None):
        """Sélection déclarative des opérations : filtres par compte, type et période."""
        sql = """
            SELECT * FROM v_operations_detail
            WHERE (:compte_id IS NULL OR compte_id = :compte_id)
              AND (:client_id IS NULL OR client_id = :client_id)
              AND (:type IS NULL OR type = :type)
              AND (:debut IS NULL OR date_operation >= :debut)
              AND (:fin IS NULL OR date_operation < date(:fin, '+1 day'))
            ORDER BY date_operation DESC, id DESC"""
        if limite:
            sql += " LIMIT :limite"
        return self._tous(sql, {"compte_id": compte_id, "client_id": client_id, "type": type_operation,
                                "debut": date_debut, "fin": date_fin, "limite": limite})

    # -------------------------------------------------------- statistiques
    def totaux_par_type(self, compte_id=None, date_debut=None, date_fin=None):
        return self._tous("""
            SELECT type, COUNT(*) AS nombre, SUM(montant_centimes) AS total_centimes
            FROM operations
            WHERE (:compte_id IS NULL OR compte_id = :compte_id)
              AND (:debut IS NULL OR date_operation >= :debut)
              AND (:fin IS NULL OR date_operation < date(:fin, '+1 day'))
            GROUP BY type ORDER BY type""", {"compte_id": compte_id, "debut": date_debut, "fin": date_fin})

    def stats_mensuelles(self, compte_id=None):
        return self._tous("""
            SELECT mois, SUM(depots) AS depots, SUM(retraits) AS retraits,
                   SUM(virements_recus) AS virements_recus, SUM(virements_emis) AS virements_emis,
                   SUM(nombre) AS nombre
            FROM v_stats_mensuelles
            WHERE (:compte_id IS NULL OR compte_id = :compte_id)
            GROUP BY mois ORDER BY mois""", {"compte_id": compte_id})

    def repartition_comptes(self):
        return self._tous("""
            SELECT type, COUNT(*) AS nombre, SUM(solde_centimes) AS encours_centimes
            FROM comptes GROUP BY type ORDER BY type""")

    def resume_global(self):
        return self._un("""
            SELECT (SELECT COUNT(*) FROM clients)                      AS nombre_clients,
                   (SELECT COUNT(*) FROM comptes)                      AS nombre_comptes,
                   (SELECT COALESCE(SUM(solde_centimes), 0) FROM comptes) AS encours_centimes,
                   (SELECT COUNT(*) FROM operations)                   AS nombre_operations,
                   (SELECT COUNT(*) FROM operations
                     WHERE date_operation >= date('now', 'localtime', 'start of month')) AS operations_du_mois""")

    def top_clients(self, limite=5):
        return self._tous("""
            SELECT cl.id, cl.prenom || ' ' || cl.nom AS titulaire, COUNT(c.id) AS nombre_comptes,
                   SUM(c.solde_centimes) AS encours_centimes
            FROM clients cl JOIN comptes c ON c.client_id = cl.id
            GROUP BY cl.id ORDER BY encours_centimes DESC LIMIT ?""", (limite,))
