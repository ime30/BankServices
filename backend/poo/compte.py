"""
PARTIE C — Programmation orientée objet
=======================================

- Classe abstraite CompteBancaire : encapsule le solde (attribut privé modifiable
  uniquement via deposer() / retirer() / crediter_virement()).
- Héritage : CompteCourant et CompteEpargne héritent de CompteBancaire.
- Polymorphisme : chaque sous-classe redéfinit regle_retrait(), montant_disponible()
  et description_regles(). Le code appelant (Banque) manipule un CompteBancaire
  sans connaître son type réel.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal

from backend.paradigmes.fonctionnel import interets_annuels
from backend.paradigmes.procedural import (
    arrondirMontant, depuisCentimes, effectuerDepot, effectuerRetrait,
    formaterMontant, verifierMontant,
)
from backend.poo.exceptions import DonneesInvalidesErreur, MontantInvalideErreur, SoldeInsuffisantErreur
from backend.poo.transaction import Transaction, TypeOperation


class CompteBancaire(ABC):
    PREFIXE = "CB"

    def __init__(self, numero, client_id, solde=Decimal("0.00"), id=None, date_creation=None):
        self._id = id
        self._numero = numero
        self._client_id = client_id
        self.__solde = arrondirMontant(solde)      # name mangling : vraiment privé
        self._date_creation = date_creation or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ------------------------------------------------------------ accesseurs
    id = property(lambda self: self._id)
    numero = property(lambda self: self._numero)
    client_id = property(lambda self: self._client_id)
    date_creation = property(lambda self: self._date_creation)

    @property
    def solde(self):
        """Lecture seule : aucun setter public pour le solde."""
        return self.__solde

    def attribuer_identite(self, identifiant, numero):
        self._id, self._numero = identifiant, numero

    def associer_client(self, client_id):
        self._client_id = client_id

    # ------------------------------------------ méthodes abstraites (polymorphisme)
    @property
    @abstractmethod
    def type_compte(self):
        """'COURANT' ou 'EPARGNE'."""

    @abstractmethod
    def regle_retrait(self, montant):
        """Retourne (autorise: bool, message: str) selon la règle propre au type de compte."""

    @abstractmethod
    def montant_disponible(self):
        """Montant maximum retirable immédiatement."""

    @abstractmethod
    def description_regles(self):
        """Texte décrivant la règle de retrait spécifique."""

    # ------------------------------------------------- opérations (template)
    def deposer(self, montant, libelle=None, date=None):
        resultat = effectuerDepot(self.__solde, montant)
        if not resultat["succes"]:
            raise MontantInvalideErreur(resultat["message"])
        self.__solde = resultat["nouveau_solde"]
        return Transaction(self._id, TypeOperation.DEPOT, resultat["montant"], self.__solde, libelle, date)

    def retirer(self, montant, libelle=None, date=None, type_operation=TypeOperation.RETRAIT, compte_lie_id=None, reference=None):
        valide, montant_ok, message = verifierMontant(montant)
        if not valide:
            raise MontantInvalideErreur(message)
        autorise, message = self.regle_retrait(montant_ok)  # appel polymorphe
        if not autorise:
            raise SoldeInsuffisantErreur(message)
        self.__solde = arrondirMontant(self.__solde - montant_ok)
        return Transaction(self._id, type_operation, montant_ok, self.__solde, libelle, date, compte_lie_id, reference)

    def crediter_virement(self, montant, libelle=None, date=None, compte_lie_id=None, reference=None):
        resultat = effectuerDepot(self.__solde, montant)
        if not resultat["succes"]:
            raise MontantInvalideErreur(resultat["message"])
        self.__solde = resultat["nouveau_solde"]
        return Transaction(self._id, TypeOperation.VIREMENT_RECU, resultat["montant"], self.__solde,
                           libelle, date, compte_lie_id, reference)

    # ---------------------------------------------------------- fabrique
    @staticmethod
    def depuis_ligne(ligne):
        """Fabrique : instancie la bonne sous-classe selon la colonne 'type'."""
        commun = dict(id=ligne["id"], numero=ligne["numero"], client_id=ligne["client_id"],
                      solde=depuisCentimes(ligne["solde_centimes"]), date_creation=ligne["date_creation"])
        if ligne["type"] == "COURANT":
            return CompteCourant(decouvert_autorise=depuisCentimes(ligne["decouvert_centimes"]), **commun)
        if ligne["type"] == "EPARGNE":
            plafond = ligne["plafond_retrait_centimes"]
            return CompteEpargne(taux_interet=Decimal(str(ligne["taux_interet"])),
                                 plafond_retrait=depuisCentimes(plafond) if plafond is not None else None, **commun)
        raise DonneesInvalidesErreur(f"Type de compte inconnu : {ligne['type']}")

    @staticmethod
    def creer(type_compte, client_id, **options):
        if type_compte == "COURANT":
            return CompteCourant(numero=None, client_id=client_id,
                                 decouvert_autorise=options.get("decouvert_autorise") or 0)
        if type_compte == "EPARGNE":
            return CompteEpargne(numero=None, client_id=client_id,
                                 taux_interet=options.get("taux_interet") if options.get("taux_interet") is not None else CompteEpargne.TAUX_DEFAUT,
                                 plafond_retrait=options.get("plafond_retrait") or CompteEpargne.PLAFOND_DEFAUT)
        raise DonneesInvalidesErreur("Le type de compte doit être COURANT ou EPARGNE.")

    def to_dict(self):
        return {
            "id": self._id, "numero": self._numero, "client_id": self._client_id,
            "type": self.type_compte, "solde": f"{self.solde:.2f}",
            "montant_disponible": f"{self.montant_disponible():.2f}",
            "regles": self.description_regles(), "date_creation": self._date_creation,
        }

    def __repr__(self):
        return f"{type(self).__name__}({self._numero}, solde={self.solde:.2f})"


class CompteCourant(CompteBancaire):
    """Compte courant : retrait autorisé jusqu'à solde + découvert autorisé."""
    PREFIXE = "CC"
    DECOUVERT_MAX = Decimal("500000.00")

    def __init__(self, numero, client_id, decouvert_autorise=Decimal("0.00"), **kwargs):
        super().__init__(numero, client_id, **kwargs)
        decouvert = arrondirMontant(decouvert_autorise)
        if decouvert < 0 or decouvert > self.DECOUVERT_MAX:
            raise DonneesInvalidesErreur(f"Le découvert autorisé doit être compris entre 0 et {formaterMontant(self.DECOUVERT_MAX)}.")
        self._decouvert_autorise = decouvert

    type_compte = "COURANT"
    decouvert_autorise = property(lambda self: self._decouvert_autorise)

    def regle_retrait(self, montant):
        resultat = effectuerRetrait(self.solde, montant, self._decouvert_autorise)
        return resultat["succes"], resultat["message"]

    def montant_disponible(self):
        return max(self.solde + self._decouvert_autorise, Decimal("0.00"))

    def description_regles(self):
        if self._decouvert_autorise > 0:
            return f"Découvert autorisé jusqu'à {formaterMontant(self._decouvert_autorise)}."
        return "Aucun découvert autorisé : le retrait ne peut pas dépasser le solde."

    def to_dict(self):
        return {**super().to_dict(), "decouvert_autorise": f"{self._decouvert_autorise:.2f}",
                "taux_interet": None, "plafond_retrait": None}


class CompteEpargne(CompteBancaire):
    """Compte épargne : jamais de solde négatif + plafond par retrait + intérêts."""
    PREFIXE = "CE"
    TAUX_DEFAUT = Decimal("2.50")
    PLAFOND_DEFAUT = Decimal("100000.00")

    def __init__(self, numero, client_id, taux_interet=TAUX_DEFAUT, plafond_retrait=PLAFOND_DEFAUT, **kwargs):
        super().__init__(numero, client_id, **kwargs)
        taux = Decimal(str(taux_interet))
        if taux < 0 or taux > 10:
            raise DonneesInvalidesErreur("Le taux d'intérêt doit être compris entre 0 % et 10 %.")
        plafond = arrondirMontant(plafond_retrait if plafond_retrait is not None else self.PLAFOND_DEFAUT)
        if plafond <= 0:
            raise DonneesInvalidesErreur("Le plafond de retrait doit être strictement positif.")
        self._taux_interet = taux
        self._plafond_retrait = plafond

    type_compte = "EPARGNE"
    taux_interet = property(lambda self: self._taux_interet)
    plafond_retrait = property(lambda self: self._plafond_retrait)

    def regle_retrait(self, montant):
        if montant > self._plafond_retrait:
            return False, (f"Retrait refusé : un compte épargne limite chaque retrait à "
                           f"{formaterMontant(self._plafond_retrait)}.")
        resultat = effectuerRetrait(self.solde, montant, 0)  # aucun découvert
        return resultat["succes"], resultat["message"]

    def montant_disponible(self):
        return min(self.solde, self._plafond_retrait)

    def calculer_interets(self):
        return interets_annuels(self.solde, self._taux_interet)

    def description_regles(self):
        return (f"Pas de découvert, retrait limité à {formaterMontant(self._plafond_retrait)} par opération, "
                f"taux d'intérêt {self._taux_interet:.2f} %.")

    def to_dict(self):
        return {**super().to_dict(), "decouvert_autorise": "0.00",
                "taux_interet": f"{self._taux_interet:.2f}",
                "plafond_retrait": f"{self._plafond_retrait:.2f}",
                "interets_annuels_estimes": f"{self.calculer_interets():.2f}"}
