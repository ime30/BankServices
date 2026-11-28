"""Tests des parties A (impératif) et B (procédural)."""
from decimal import Decimal

import pytest

from backend.paradigmes.imperatif import (
    calculer_solde_imperatif, calculer_totaux_imperatif, traiter_retrait_imperatif, verifier_retrait_imperatif,
)
from backend.paradigmes.procedural import (
    calculerSolde, calculerTotalOperations, depuisCentimes, effectuerDepot, effectuerRetrait,
    enCentimes, formaterMontant, verifierMontant,
)

OPERATIONS = [
    {"type": "DEPOT", "montant": "10000"},
    {"type": "RETRAIT", "montant": "2500.50"},
    {"type": "VIREMENT_RECU", "montant": "1000"},
    {"type": "VIREMENT_EMIS", "montant": "499.50"},
]


# ------------------------------------------------------------- Partie A
def test_exemple_enonce_retrait_12000_sur_50000():
    r = traiter_retrait_imperatif(50000, 12000)
    assert r["accepte"] is True
    assert r["nouveau_solde"] == Decimal("38000")
    assert len(r["etapes"]) == 5


def test_retrait_superieur_au_solde_refuse():
    r = traiter_retrait_imperatif(5000, 12000)
    assert r["accepte"] is False
    assert r["nouveau_solde"] == Decimal("5000")
    assert "insuffisant" in r["message"]


def test_retrait_avec_decouvert():
    assert verifier_retrait_imperatif(1000, 3000, 2000)[0] is True
    assert verifier_retrait_imperatif(1000, 3000.01, 2000)[0] is False


def test_calcul_solde_par_boucle():
    assert calculer_solde_imperatif(0, OPERATIONS) == Decimal("8000.00")


def test_totaux_par_boucle():
    t = calculer_totaux_imperatif(OPERATIONS)
    assert t["total_depots"] == Decimal("10000")
    assert t["total_retraits"] == Decimal("2500.50")
    assert t["nombre_operations"] == 4


# ------------------------------------------------------------- Partie B
@pytest.mark.parametrize("valeur, attendu", [
    ("100", True), ("100.5", True), ("100,25", True), (0.01, True),
    (0, False), (-5, False), ("abc", False), ("", False), (None, False), ("1.234", False), ("1e9", False),
])
def test_verifier_montant(valeur, attendu):
    assert verifierMontant(valeur)[0] is attendu


def test_calculer_solde():
    assert calculerSolde("1000", OPERATIONS) == Decimal("9000.00")


def test_effectuer_depot():
    r = effectuerDepot(Decimal("100.10"), "0.20")
    assert r["succes"] and r["nouveau_solde"] == Decimal("100.30")   # pas d'erreur de flottant


def test_effectuer_depot_montant_negatif_refuse():
    r = effectuerDepot(100, -10)
    assert not r["succes"] and r["nouveau_solde"] == Decimal("100.00")


def test_effectuer_retrait():
    assert effectuerRetrait(50000, 12000)["nouveau_solde"] == Decimal("38000.00")
    assert effectuerRetrait(100, 200)["succes"] is False
    assert effectuerRetrait(100, 200, decouvert_autorise=100)["nouveau_solde"] == Decimal("-100.00")


def test_calculer_total_operations():
    assert calculerTotalOperations(OPERATIONS, "RETRAIT") == Decimal("2500.50")
    assert calculerTotalOperations(OPERATIONS)["total_virements_emis"] == Decimal("499.50")
    with pytest.raises(ValueError):
        calculerTotalOperations(OPERATIONS, "INCONNU")


def test_conversions_monetaires():
    assert enCentimes(Decimal("12.34")) == 1234
    assert depuisCentimes(1234) == Decimal("12.34")
    assert formaterMontant(Decimal("1234567.5")) == "1 234 567,50 DA"
