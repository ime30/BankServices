"""Tests de la partie D (fonctionnel), de la partie E (SQL déclaratif) et de l'API Web."""
import copy
from decimal import Decimal

from backend.paradigmes import fonctionnel as fn

OPERATIONS = (
    {"type": "DEPOT", "montant": "1000.00", "date": "2026-10-05 10:00:00"},
    {"type": "RETRAIT", "montant": "300.00", "date": "2026-10-20 11:00:00"},
    {"type": "VIREMENT_EMIS", "montant": "20000.00", "date": "2026-11-02 09:00:00"},
    {"type": "VIREMENT_RECU", "montant": "500.00", "date": "2026-11-10 15:00:00"},
    {"type": "RETRAIT", "montant": "100.00", "date": "2026-11-15 16:00:00"},
)


# --------------------------------------------------------------- Partie D
def test_filter_par_type_et_periode():
    assert len(fn.filtrer_par_type(OPERATIONS, "RETRAIT")) == 2
    assert len(fn.filtrer_par_periode(OPERATIONS, "2026-11-01", "2026-11-30")) == 3


def test_map_transformation_affichage():
    lignes = fn.transformer_pour_affichage(OPERATIONS)
    assert lignes[0]["libelle_type"] == "Dépôt" and lignes[0]["sens"] == "credit"
    assert lignes[1]["montant_signe"] == "-300.00"


def test_reduce_totaux():
    assert fn.somme_montants(OPERATIONS) == Decimal("21900.00")
    stats = fn.statistiques(OPERATIONS)
    assert stats["total_retraits"] == Decimal("400.00")
    assert stats["flux_net"] == Decimal("1500.00") - Decimal("20400.00")
    assert fn.regrouper_par_mois(OPERATIONS)["2026-11"]["debits"] == Decimal("20100.00")


def test_frais_simules():
    frais = fn.calculer_frais(OPERATIONS, "COURANT", nombre_mois=2)
    assert frais["tenue_de_compte"] == Decimal("300.00")
    assert frais["retraits"] == Decimal("40.00")
    assert frais["virements"] == Decimal("100.00")      # 0,5 % de 20 000
    assert fn.frais_virement("1000") == Decimal("50.00")      # minimum
    assert fn.frais_virement("500000") == Decimal("500.00")   # maximum


def test_fonctions_pures_ne_modifient_pas_les_entrees():
    entree = [dict(op) for op in OPERATIONS]
    sauvegarde = copy.deepcopy(entree)
    fn.statistiques(entree)
    fn.transformer_pour_affichage(entree)
    fn.calculer_frais(entree, "COURANT")
    assert entree == sauvegarde
    # même entrée -> même sortie
    assert fn.statistiques(entree) == fn.statistiques(entree)


def test_pure_contre_impure():
    compte = {"numero": "CC-1", "solde": Decimal("1000")}
    nouveau = fn.appliquer_frais_pur(compte, "150")
    assert compte["solde"] == Decimal("1000") and nouveau["solde"] == Decimal("850")
    fn.appliquer_frais_impur(compte, "150")
    assert compte["solde"] == Decimal("850")   # l'original a été modifié : effet de bord


def test_composition():
    pipeline = fn.composer(lambda ops: fn.filtrer_par_type(ops, "RETRAIT"), fn.somme_montants)
    assert pipeline(OPERATIONS) == Decimal("400.00")


# ------------------------------------- Partie E : SQL == calcul fonctionnel
def test_agregation_sql_coherente_avec_reduce(banque, client_et_comptes):
    _, courant, epargne = client_et_comptes
    banque.deposer(courant.id, "1234.56")
    banque.retirer(courant.id, "234.56")
    banque.virer(courant.id, epargne.id, "500")
    stats = banque.statistiques(courant.id)
    sql = {p["type"]: Decimal(p["total"]) for p in stats["par_type"]}
    assert sql["DEPOT"] == Decimal(stats["totaux"]["total_depots"]) == Decimal("51234.56")
    assert sql["RETRAIT"] == Decimal(stats["totaux"]["total_retraits"])


def test_contrainte_check_sql_montant_positif(banque, client_et_comptes):
    import sqlite3
    import pytest
    _, courant, _ = client_et_comptes
    with pytest.raises(sqlite3.IntegrityError):
        banque._depot._cx.execute(
            "INSERT INTO operations (compte_id, type, montant_centimes, solde_apres_centimes, date_operation) "
            "VALUES (?, 'DEPOT', -5, 0, '2026-01-01')", (courant.id,))


# ------------------------------------------------------------------- API
def test_api_parcours_complet(api_client):
    r = api_client.post("/api/clients", json={"nom": "Test", "prenom": "Etudiant", "email": "etu@test.dz"})
    assert r.status_code == 201
    client_id = r.json()["client"]["id"]

    r = api_client.post("/api/comptes", json={"client_id": client_id, "type": "COURANT", "solde_initial": "50000"})
    assert r.status_code == 201
    compte_id = r.json()["compte"]["id"]

    r = api_client.post("/api/operations/retrait", json={"compte_id": compte_id, "montant": "12000"})
    assert r.status_code == 201 and r.json()["nouveau_solde"] == "38000.00"

    r = api_client.post("/api/operations/retrait", json={"compte_id": compte_id, "montant": "999999"})
    assert r.status_code == 409 and "insuffisant" in r.json()["detail"]

    r = api_client.post("/api/operations/depot", json={"compte_id": compte_id, "montant": "-5"})
    assert r.status_code == 422 and "positif" in r.json()["detail"]

    r = api_client.post("/api/operations/virement", json={"compte_source_id": compte_id, "compte_destination_id": 1, "montant": "1000"})
    assert r.status_code == 201

    assert api_client.get(f"/api/comptes/{compte_id}/solde").json()["solde"] == "37000.00"
    ops = api_client.get(f"/api/comptes/{compte_id}/operations", params={"type": "RETRAIT"}).json()
    assert len(ops) == 1
    assert api_client.get("/api/clients", params={"q": "etudiant"}).json()[0]["id"] == client_id


def test_api_erreurs_comprehensibles(api_client):
    assert api_client.get("/api/clients/9999").json()["detail"].startswith("Aucun client")
    r = api_client.post("/api/operations/depot", json={"compte_id": 1})
    assert r.status_code == 422 and "montant" in r.json()["detail"]
    r = api_client.get("/api/operations", params={"date_debut": "pas-une-date"})
    assert r.status_code == 422 and "AAAA-MM-JJ" in r.json()["detail"]


def test_api_statistiques_et_simulation(api_client):
    stats = api_client.get("/api/statistiques").json()
    assert stats["resume"]["nombre_clients"] == 8 and stats["par_mois"]
    r = api_client.post("/api/simulation/retrait", json={"solde": 50000, "montant": 12000}).json()
    assert r["accepte"] and r["nouveau_solde"] == "38000.00"


def test_api_sert_interface_web(api_client):
    r = api_client.get("/")
    assert r.status_code == 200 and "BankServices" in r.text
