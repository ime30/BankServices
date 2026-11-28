"""API REST FastAPI de BankServices + service des fichiers de l'interface Web.

Les routes sont déclarées avec des décorateurs (@app.get, @app.post) : style
déclaratif. Chaque route crée une Banque (POO) liée à une connexion SQLite.
"""
from pathlib import Path
from typing import Optional, Union

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.donnees.depot_sql import DepotSQL, ouvrir_connexion
from backend.paradigmes.imperatif import traiter_retrait_imperatif
from backend.paradigmes.procedural import convertirMontant, formaterMontant
from backend.poo.banque import Banque
from backend.poo.exceptions import BanqueErreur, MontantInvalideErreur

DOSSIER_FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
Montant = Union[str, int, float]

app = FastAPI(title="BankServices API", version="1.0.0",
              description="Simulateur pédagogique de gestion des services bancaires (données fictives).")


# ------------------------------------------------------------ dépendances
def get_banque():
    depot = DepotSQL(ouvrir_connexion())
    try:
        yield Banque(depot)
    finally:
        depot.fermer()


# --------------------------------------------------- gestion des erreurs
@app.exception_handler(BanqueErreur)
def erreur_metier(_: Request, exc: BanqueErreur):
    return JSONResponse(status_code=exc.code_http, content={"detail": exc.message, "type": type(exc).__name__})


@app.exception_handler(RequestValidationError)
def erreur_validation(_: Request, exc: RequestValidationError):
    champs = ", ".join(str(e["loc"][-1]) for e in exc.errors())
    return JSONResponse(status_code=422, content={"detail": f"Données invalides ou manquantes : {champs}."})


# ------------------------------------------------------------------ schémas
class ClientEntree(BaseModel):
    nom: str
    prenom: str
    email: str
    telephone: Optional[str] = ""
    adresse: Optional[str] = ""


class ClientModification(BaseModel):
    nom: Optional[str] = None
    prenom: Optional[str] = None
    email: Optional[str] = None
    telephone: Optional[str] = None
    adresse: Optional[str] = None


class CompteEntree(BaseModel):
    client_id: int
    type: str = Field(pattern="^(COURANT|EPARGNE)$")
    solde_initial: Optional[Montant] = 0
    decouvert_autorise: Optional[Montant] = None
    taux_interet: Optional[Montant] = None
    plafond_retrait: Optional[Montant] = None


class AssociationEntree(BaseModel):
    client_id: int


class OperationEntree(BaseModel):
    compte_id: int
    montant: Montant
    libelle: Optional[str] = None


class VirementEntree(BaseModel):
    compte_source_id: int
    compte_destination_id: int
    montant: Montant
    libelle: Optional[str] = None


class SimulationEntree(BaseModel):
    solde: Montant = 50000
    montant: Montant = 12000
    decouvert_autorise: Montant = 0


def _option_montant(valeur, champ):
    if valeur in (None, ""):
        return None
    montant = convertirMontant(valeur)
    if montant is None:
        raise MontantInvalideErreur(f"Le champ « {champ} » doit être un nombre.")
    return montant


# ================================================================ clients
@app.get("/api/clients")
def lister_clients(q: Optional[str] = None, banque: Banque = Depends(get_banque)):
    return banque.rechercher_clients(q)


@app.post("/api/clients", status_code=201)
def ajouter_client(entree: ClientEntree, banque: Banque = Depends(get_banque)):
    client = banque.ajouter_client(**entree.model_dump())
    return {"message": f"Client {client.nom_complet} ajouté avec succès.", "client": client.to_dict()}


@app.get("/api/clients/{client_id}")
def fiche_client(client_id: int, banque: Banque = Depends(get_banque)):
    client = banque.obtenir_client(client_id)
    fiche = client.to_dict(avec_comptes=True)
    fiche["dernieres_operations"] = banque.historique(client_id=client_id, limite=10)
    return fiche


@app.put("/api/clients/{client_id}")
def modifier_client(client_id: int, entree: ClientModification, banque: Banque = Depends(get_banque)):
    client = banque.modifier_client(client_id, **entree.model_dump(exclude_none=True))
    return {"message": f"Les informations de {client.nom_complet} ont été mises à jour.", "client": client.to_dict()}


# ================================================================ comptes
@app.get("/api/comptes")
def lister_comptes(client_id: Optional[int] = None, type: Optional[str] = None, q: Optional[str] = None,
                   banque: Banque = Depends(get_banque)):
    return banque.lister_comptes(client_id, type or None, q)


@app.post("/api/comptes", status_code=201)
def creer_compte(entree: CompteEntree, banque: Banque = Depends(get_banque)):
    compte = banque.creer_compte(
        entree.client_id, entree.type, entree.solde_initial,
        _option_montant(entree.decouvert_autorise, "découvert autorisé"),
        _option_montant(entree.taux_interet, "taux d'intérêt"),
        _option_montant(entree.plafond_retrait, "plafond de retrait"))
    libelle = "courant" if entree.type == "COURANT" else "épargne"
    return {"message": f"Compte {libelle} {compte.numero} créé avec succès.", "compte": compte.to_dict()}


@app.get("/api/comptes/{compte_id}")
def informations_compte(compte_id: int, banque: Banque = Depends(get_banque)):
    compte = banque.obtenir_compte(compte_id)
    client = banque.obtenir_client(compte.client_id)
    return {**compte.to_dict(), "titulaire": client.nom_complet,
            "dernieres_operations": banque.historique(compte_id, limite=10)}


@app.get("/api/comptes/{compte_id}/solde")
def consulter_solde(compte_id: int, banque: Banque = Depends(get_banque)):
    compte = banque.obtenir_compte(compte_id)
    return {"compte_id": compte.id, "numero": compte.numero, "type": compte.type_compte,
            "solde": f"{compte.solde:.2f}", "montant_disponible": f"{compte.montant_disponible():.2f}",
            "regles": compte.description_regles()}


@app.put("/api/comptes/{compte_id}/client")
def associer_compte(compte_id: int, entree: AssociationEntree, banque: Banque = Depends(get_banque)):
    compte = banque.associer_compte(compte_id, entree.client_id)
    client = banque.obtenir_client(entree.client_id)
    return {"message": f"Le compte {compte.numero} est maintenant associé à {client.nom_complet}.",
            "compte": compte.to_dict()}


@app.get("/api/comptes/{compte_id}/operations")
def operations_compte(compte_id: int, type: Optional[str] = None, date_debut: Optional[str] = None,
                      date_fin: Optional[str] = None, banque: Banque = Depends(get_banque)):
    return banque.historique(compte_id, type or None, date_debut, date_fin)


@app.get("/api/comptes/{compte_id}/frais")
def frais_compte(compte_id: int, date_debut: Optional[str] = None, date_fin: Optional[str] = None,
                 banque: Banque = Depends(get_banque)):
    return banque.frais_simules(compte_id, date_debut, date_fin)


# ============================================================= opérations
@app.post("/api/operations/depot", status_code=201)
def depot(entree: OperationEntree, banque: Banque = Depends(get_banque)):
    t = banque.deposer(entree.compte_id, entree.montant, entree.libelle)
    return {"message": f"Dépôt de {formaterMontant(t.montant)} effectué avec succès.",
            "operation": t.to_dict(), "nouveau_solde": f"{t.solde_apres:.2f}"}


@app.post("/api/operations/retrait", status_code=201)
def retrait(entree: OperationEntree, banque: Banque = Depends(get_banque)):
    t = banque.retirer(entree.compte_id, entree.montant, entree.libelle)
    return {"message": f"Retrait de {formaterMontant(t.montant)} effectué avec succès.",
            "operation": t.to_dict(), "nouveau_solde": f"{t.solde_apres:.2f}"}


@app.post("/api/operations/virement", status_code=201)
def virement(entree: VirementEntree, banque: Banque = Depends(get_banque)):
    debit, credit = banque.virer(entree.compte_source_id, entree.compte_destination_id, entree.montant, entree.libelle)
    return {"message": f"Virement de {formaterMontant(debit.montant)} effectué avec succès (réf. {debit.reference}).",
            "debit": debit.to_dict(), "credit": credit.to_dict(),
            "nouveau_solde": f"{debit.solde_apres:.2f}"}


@app.get("/api/operations")
def historique(compte_id: Optional[int] = None, client_id: Optional[int] = None, type: Optional[str] = None,
               date_debut: Optional[str] = None, date_fin: Optional[str] = None, limite: Optional[int] = None,
               banque: Banque = Depends(get_banque)):
    return banque.historique(compte_id, type or None, date_debut, date_fin, client_id, limite)


# ========================================================== statistiques
@app.get("/api/statistiques")
def statistiques(compte_id: Optional[int] = None, date_debut: Optional[str] = None,
                 date_fin: Optional[str] = None, banque: Banque = Depends(get_banque)):
    return banque.statistiques(compte_id, date_debut, date_fin)


@app.post("/api/simulation/retrait")
def simulation_retrait(entree: SimulationEntree):
    """Simulateur pédagogique de la Partie A (style impératif, trace des étapes)."""
    valeurs = {k: convertirMontant(v) for k, v in entree.model_dump().items()}
    for champ, valeur in valeurs.items():
        if valeur is None:
            raise MontantInvalideErreur(f"Le champ « {champ} » doit être un nombre.")
    r = traiter_retrait_imperatif(valeurs["solde"], valeurs["montant"], valeurs["decouvert_autorise"])
    return {**r, "ancien_solde": f"{r['ancien_solde']:.2f}", "montant": f"{r['montant']:.2f}",
            "nouveau_solde": f"{r['nouveau_solde']:.2f}"}


@app.get("/api/sante")
def sante():
    return {"statut": "ok", "application": "BankServices"}


# Interface Web (HTML/CSS/JS) servie à la racine — monté en dernier
app.mount("/", StaticFiles(directory=DOSSIER_FRONTEND, html=True), name="frontend")
