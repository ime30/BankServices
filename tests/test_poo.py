"""Tests de la partie C (POO) et des règles fonctionnelles de l'énoncé (section 5)."""
from decimal import Decimal

import pytest

from backend.poo.client import Client
from backend.poo.compte import CompteBancaire, CompteCourant, CompteEpargne
from backend.poo.exceptions import (
    CompteIntrouvableErreur, DonneesInvalidesErreur, MontantInvalideErreur,
    SoldeInsuffisantErreur, VirementInvalideErreur,
)


# --------------------------------------------------- classes et héritage
def test_heritage():
    assert issubclass(CompteCourant, CompteBancaire)
    assert issubclass(CompteEpargne, CompteBancaire)
    with pytest.raises(TypeError):
        CompteBancaire("X", 1)  # classe abstraite non instanciable


def test_encapsulation_du_solde():
    compte = CompteCourant("CC-1", 1, solde=Decimal("100"))
    with pytest.raises(AttributeError):
        compte.solde = Decimal("1000000")      # pas de setter public
    compte.deposer("50")
    assert compte.solde == Decimal("150.00")


def test_polymorphisme_regle_de_retrait():
    """Même appel retirer(), comportement différent selon le type réel."""
    comptes = [CompteCourant("CC", 1, solde=Decimal("1000"), decouvert_autorise=Decimal("500")),
               CompteEpargne("CE", 1, solde=Decimal("1000"))]
    resultats = []
    for compte in comptes:
        try:
            compte.retirer("1200")
            resultats.append("accepte")
        except SoldeInsuffisantErreur:
            resultats.append("refuse")
    assert resultats == ["accepte", "refuse"]


def test_epargne_plafond_par_retrait():
    compte = CompteEpargne("CE", 1, solde=Decimal("500000"), plafond_retrait=Decimal("100000"))
    with pytest.raises(SoldeInsuffisantErreur, match="limite chaque retrait"):
        compte.retirer("100000.01")
    compte.retirer("100000")
    assert compte.solde == Decimal("400000.00")


def test_validation_client():
    with pytest.raises(DonneesInvalidesErreur):
        Client("B", "Amina", "amina@test.dz")
    with pytest.raises(DonneesInvalidesErreur):
        Client("Benali", "Amina", "pas-un-email")
    c = Client("benali", "amina", "AMINA@Test.dz")
    assert c.nom_complet == "Amina BENALI" and c.email == "amina@test.dz"


# --------------------------------------------- règles fonctionnelles (§5)
def test_regle1_un_client_plusieurs_comptes(banque, client_et_comptes):
    client, _, _ = client_et_comptes
    assert len(banque.obtenir_client(client.id).comptes) == 2


def test_regle2_identifiants_uniques(banque, client_et_comptes):
    numeros = [c["numero"] for c in banque.lister_comptes()]
    assert len(numeros) == len(set(numeros))


def test_regle3_depot_strictement_positif(banque, client_et_comptes):
    _, courant, _ = client_et_comptes
    for montant in (0, -100, "abc"):
        with pytest.raises(MontantInvalideErreur):
            banque.deposer(courant.id, montant)


def test_regle4_retrait_et_decouvert(banque, client_et_comptes):
    _, courant, _ = client_et_comptes          # 50 000 + découvert 20 000
    banque.retirer(courant.id, "65000")
    assert banque.obtenir_compte(courant.id).solde == Decimal("-15000.00")
    with pytest.raises(SoldeInsuffisantErreur):
        banque.retirer(courant.id, "5000.01")


def test_regle5_virement_comptes_distincts(banque, client_et_comptes):
    _, courant, _ = client_et_comptes
    with pytest.raises(VirementInvalideErreur):
        banque.virer(courant.id, courant.id, "100")


def test_regle6_virement_atomique(banque, client_et_comptes):
    _, courant, epargne = client_et_comptes
    debit, credit = banque.virer(courant.id, epargne.id, "10000")
    assert banque.obtenir_compte(courant.id).solde == Decimal("40000.00")
    assert banque.obtenir_compte(epargne.id).solde == Decimal("110000.00")
    assert debit.reference == credit.reference
    # échec : solde insuffisant -> aucun des deux comptes n'est modifié
    with pytest.raises(SoldeInsuffisantErreur):
        banque.virer(courant.id, epargne.id, "1000000")
    assert banque.obtenir_compte(courant.id).solde == Decimal("40000.00")
    assert banque.obtenir_compte(epargne.id).solde == Decimal("110000.00")


def test_regle6_rollback_si_credit_echoue(banque, client_et_comptes):
    """Le débit est annulé si le compte destinataire n'existe pas."""
    _, courant, _ = client_et_comptes
    nb_avant = len(banque.historique(courant.id))
    with pytest.raises(CompteIntrouvableErreur):
        banque.virer(courant.id, 9999, "1000")
    assert banque.obtenir_compte(courant.id).solde == Decimal("50000.00")
    assert len(banque.historique(courant.id)) == nb_avant


def test_regle7_historique(banque, client_et_comptes):
    _, courant, epargne = client_et_comptes
    banque.deposer(courant.id, "500")
    banque.retirer(courant.id, "200")
    banque.virer(courant.id, epargne.id, "100")
    types = [op["type"] for op in banque.historique(courant.id)]
    assert sorted(types) == ["DEPOT", "DEPOT", "RETRAIT", "VIREMENT_EMIS"]   # dépôt initial inclus
    with pytest.raises(SoldeInsuffisantErreur):
        banque.retirer(courant.id, "999999")          # opération refusée...
    assert len(banque.historique(courant.id)) == 4    # ...non enregistrée


def test_regle8_precision_decimale(banque, client_et_comptes):
    _, courant, _ = client_et_comptes
    for _ in range(10):
        banque.deposer(courant.id, "0.10")
    assert banque.obtenir_compte(courant.id).solde == Decimal("50001.00")


def test_recherche_et_modification_client(banque, client_et_comptes):
    client, courant, _ = client_et_comptes
    assert banque.rechercher_clients("amina")[0]["id"] == client.id
    assert banque.rechercher_clients(courant.numero)[0]["id"] == client.id
    banque.modifier_client(client.id, telephone="0661000000")
    assert banque.obtenir_client(client.id).telephone == "0661000000"


def test_email_unique(banque, client_et_comptes):
    with pytest.raises(DonneesInvalidesErreur, match="email"):
        banque.ajouter_client("Autre", "Personne", "amina@test.dz")


def test_associer_compte(banque, client_et_comptes):
    _, courant, _ = client_et_comptes
    autre = banque.ajouter_client("Haddad", "Karim", "karim@test.dz")
    banque.associer_compte(courant.id, autre.id)
    assert banque.obtenir_compte(courant.id).client_id == autre.id
