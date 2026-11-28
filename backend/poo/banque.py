"""Classe Banque : façade orientée objet qui orchestre clients, comptes et
transactions, et délègue la persistance au dépôt SQL (composition)."""
import sqlite3
import uuid
from datetime import date as date_cls
from decimal import Decimal

from backend.paradigmes import fonctionnel as fn
from backend.paradigmes.procedural import depuisCentimes, enCentimes, verifierMontant
from backend.poo.client import Client
from backend.poo.compte import CompteBancaire
from backend.poo.exceptions import (
    ClientIntrouvableErreur, CompteIntrouvableErreur, DonneesInvalidesErreur,
    MontantInvalideErreur, VirementInvalideErreur,
)
from backend.poo.transaction import Transaction, TypeOperation

TYPES_OPERATION = {t.value for t in TypeOperation}


def _valider_date(valeur, champ):
    if not valeur:
        return None
    try:
        return date_cls.fromisoformat(str(valeur)).isoformat()
    except ValueError:
        raise DonneesInvalidesErreur(f"La {champ} doit être au format AAAA-MM-JJ.")


def _operation_depuis_ligne(ligne):
    """Ligne SQL -> dictionnaire d'opération en DA (utilisé par l'API et le module fonctionnel)."""
    return {
        "id": ligne["id"], "compte_id": ligne["compte_id"], "numero_compte": ligne["numero_compte"],
        "type_compte": ligne["type_compte"], "titulaire": ligne["titulaire"], "type": ligne["type"],
        "montant": f"{depuisCentimes(ligne['montant_centimes']):.2f}",
        "solde_apres": f"{depuisCentimes(ligne['solde_apres_centimes']):.2f}",
        "libelle": ligne["libelle"], "date": ligne["date_operation"],
        "compte_lie_id": ligne["compte_lie_id"], "numero_compte_lie": ligne["numero_compte_lie"],
        "reference": ligne["reference"],
    }


class Banque:
    def __init__(self, depot, nom="BankServices"):
        self.nom = nom
        self._depot = depot

    # ============================================================ clients
    def ajouter_client(self, nom, prenom, email, telephone="", adresse=""):
        client = Client(nom, prenom, email, telephone, adresse)
        try:
            with self._depot.transaction():
                client.attribuer_id(self._depot.inserer_client(client))
        except sqlite3.IntegrityError:
            raise DonneesInvalidesErreur("Un client utilise déjà cette adresse email.")
        return client

    def obtenir_client(self, client_id):
        ligne = self._depot.client_par_id(client_id)
        if not ligne:
            raise ClientIntrouvableErreur(f"Aucun client ne correspond à l'identifiant {client_id}.")
        client = Client.depuis_ligne(ligne)
        for ligne_compte in self._depot.lister_comptes(client_id=client_id):
            client.ajouter_compte(CompteBancaire.depuis_ligne(ligne_compte))
        return client

    def modifier_client(self, client_id, **champs):
        client = self.obtenir_client(client_id)
        client.modifier(**champs)
        try:
            with self._depot.transaction():
                self._depot.maj_client(client)
        except sqlite3.IntegrityError:
            raise DonneesInvalidesErreur("Un autre client utilise déjà cette adresse email.")
        return client

    def rechercher_clients(self, terme=None):
        return [{**{k: v for k, v in l.items() if k != "solde_total_centimes"},
                 "nom_complet": f"{l['prenom']} {l['nom']}",
                 "solde_total": f"{depuisCentimes(l['solde_total_centimes']):.2f}"}
                for l in self._depot.rechercher_clients(terme)]

    # ============================================================ comptes
    def creer_compte(self, client_id, type_compte, solde_initial=0, decouvert_autorise=None,
                     taux_interet=None, plafond_retrait=None, date=None):
        self.obtenir_client(client_id)  # vérifie l'existence
        compte = CompteBancaire.creer(type_compte, client_id, decouvert_autorise=decouvert_autorise,
                                      taux_interet=taux_interet, plafond_retrait=plafond_retrait)
        if date:
            compte._date_creation = date.strftime("%Y-%m-%d %H:%M:%S")
        depot_initial = None
        if solde_initial not in (None, "", 0, "0"):
            valide, depot_initial, message = verifierMontant(solde_initial)
            if not valide:
                raise MontantInvalideErreur(f"Dépôt initial : {message}")
        options = compte.to_dict()
        with self._depot.transaction():
            identifiant, numero = self._depot.inserer_compte(
                compte, 0, enCentimes(Decimal(options["decouvert_autorise"])),
                float(options["taux_interet"] or 0),
                enCentimes(Decimal(options["plafond_retrait"])) if options["plafond_retrait"] else None)
            compte.attribuer_identite(identifiant, numero)
            if depot_initial:
                self._enregistrer(compte, compte.deposer(depot_initial, "Dépôt initial à l'ouverture", date))
        return compte

    def obtenir_compte(self, compte_id):
        ligne = self._depot.compte_par_id(compte_id)
        if not ligne:
            raise CompteIntrouvableErreur(f"Aucun compte ne correspond à l'identifiant {compte_id}.")
        return CompteBancaire.depuis_ligne(ligne)

    def obtenir_compte_par_numero(self, numero):
        ligne = self._depot.compte_par_numero(numero)
        if not ligne:
            raise CompteIntrouvableErreur(f"Le compte {numero} n'existe pas.")
        return CompteBancaire.depuis_ligne(ligne)

    def lister_comptes(self, client_id=None, type_compte=None, terme=None):
        if type_compte and type_compte not in ("COURANT", "EPARGNE"):
            raise DonneesInvalidesErreur("Le type de compte doit être COURANT ou EPARGNE.")
        resultat = []
        for ligne in self._depot.lister_comptes(client_id, type_compte, terme):
            compte = CompteBancaire.depuis_ligne(ligne)  # objet polymorphe
            resultat.append({**compte.to_dict(), "titulaire": ligne["titulaire"],
                             "nombre_operations": ligne["nombre_operations"]})
        return resultat

    def associer_compte(self, compte_id, client_id):
        compte = self.obtenir_compte(compte_id)
        self.obtenir_client(client_id)
        compte.associer_client(client_id)
        with self._depot.transaction():
            self._depot.maj_titulaire(compte_id, client_id)
        return compte

    # ========================================================= opérations
    def _enregistrer(self, compte, transaction):
        """Persiste le nouveau solde ET l'opération dans l'historique (règle 7)."""
        self._depot.maj_solde(compte.id, enCentimes(compte.solde))
        transaction.attribuer_id(self._depot.inserer_operation(
            transaction, enCentimes(transaction.montant), enCentimes(transaction.solde_apres)))
        return transaction

    def deposer(self, compte_id, montant, libelle=None, date=None):
        with self._depot.transaction():
            compte = self.obtenir_compte(compte_id)
            transaction = compte.deposer(montant, libelle, date)
            self._enregistrer(compte, transaction)
        return transaction

    def retirer(self, compte_id, montant, libelle=None, date=None):
        with self._depot.transaction():
            compte = self.obtenir_compte(compte_id)
            transaction = compte.retirer(montant, libelle, date)  # règle polymorphe
            self._enregistrer(compte, transaction)
        return transaction

    def virer(self, compte_source_id, compte_destination_id, montant, libelle=None, date=None):
        """Virement ATOMIQUE : débit + crédit dans une même transaction SQL.
        Si l'une des étapes échoue, aucune n'est conservée (règle 6)."""
        if compte_source_id is None or compte_destination_id is None:
            raise VirementInvalideErreur("Les comptes source et destination sont obligatoires.")
        if int(compte_source_id) == int(compte_destination_id):
            raise VirementInvalideErreur("Un virement doit concerner deux comptes distincts.")
        reference = "VIR-" + uuid.uuid4().hex[:10].upper()
        with self._depot.transaction():
            source = self.obtenir_compte(compte_source_id)
            destination = self.obtenir_compte(compte_destination_id)
            texte = libelle or "Virement"
            debit = source.retirer(montant, f"{texte} vers {destination.numero}", date,
                                   TypeOperation.VIREMENT_EMIS, destination.id, reference)
            self._enregistrer(source, debit)
            credit = destination.crediter_virement(debit.montant, f"{texte} de {source.numero}", date,
                                                   source.id, reference)
            self._enregistrer(destination, credit)
        return debit, credit

    # ======================================================= consultation
    def historique(self, compte_id=None, type_operation=None, date_debut=None, date_fin=None,
                   client_id=None, limite=None):
        if compte_id is not None:
            self.obtenir_compte(compte_id)
        if type_operation and type_operation not in TYPES_OPERATION:
            raise DonneesInvalidesErreur("Type d'opération inconnu.")
        debut = _valider_date(date_debut, "date de début")
        fin = _valider_date(date_fin, "date de fin")
        if debut and fin and debut > fin:
            raise DonneesInvalidesErreur("La date de début doit précéder la date de fin.")
        lignes = self._depot.operations(compte_id, type_operation or None, debut, fin, client_id, limite)
        return [_operation_depuis_ligne(l) for l in lignes]

    def statistiques(self, compte_id=None, date_debut=None, date_fin=None):
        """Combine agrégations SQL (déclaratif) et fonctions pures (fonctionnel)."""
        operations = self.historique(compte_id, None, date_debut, date_fin)
        stats_fn = fn.statistiques(operations)                           # fonctionnel
        par_type_sql = self._depot.totaux_par_type(compte_id,            # déclaratif
                                                   _valider_date(date_debut, "date de début"),
                                                   _valider_date(date_fin, "date de fin"))
        resume = self._depot.resume_global()
        a_texte = lambda d: {k: (f"{v:.2f}" if isinstance(v, Decimal) else v) for k, v in d.items()}
        resultat = {
            "resume": {**resume, "encours": f"{depuisCentimes(resume['encours_centimes']):.2f}"},
            "totaux": a_texte(stats_fn),
            "par_type": [{"type": l["type"], "libelle": fn.LIBELLES_TYPES[l["type"]], "nombre": l["nombre"],
                          "total": f"{depuisCentimes(l['total_centimes']):.2f}"} for l in par_type_sql],
            "par_mois": [{"mois": l["mois"], **{k: f"{depuisCentimes(l[k]):.2f}" for k in
                          ("depots", "retraits", "virements_recus", "virements_emis")}, "nombre": l["nombre"]}
                         for l in self._depot.stats_mensuelles(compte_id)],
            "repartition_comptes": [{"type": l["type"], "nombre": l["nombre"],
                                     "encours": f"{depuisCentimes(l['encours_centimes']):.2f}"}
                                    for l in self._depot.repartition_comptes()],
            "top_clients": [{**l, "encours": f"{depuisCentimes(l['encours_centimes']):.2f}"}
                            for l in self._depot.top_clients()],
        }
        if compte_id is not None:
            compte = self.obtenir_compte(compte_id)
            mois = max(1, len({op["date"][:7] for op in operations}))
            resultat["frais_simules"] = a_texte(fn.calculer_frais(operations, compte.type_compte, mois))
            resultat["compte"] = compte.to_dict()
        return resultat

    def frais_simules(self, compte_id, date_debut=None, date_fin=None):
        compte = self.obtenir_compte(compte_id)
        operations = self.historique(compte_id, None, date_debut, date_fin)
        mois = max(1, len({op["date"][:7] for op in operations}))
        frais = fn.calculer_frais(operations, compte.type_compte, mois)
        return {"compte": compte.numero, "nombre_mois": mois,
                **{k: f"{v:.2f}" for k, v in frais.items()}}
