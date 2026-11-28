"""Classe Client : données personnelles validées + liste de comptes (association 1..*)."""
import re
from datetime import datetime
from decimal import Decimal

from backend.poo.exceptions import DonneesInvalidesErreur

_RE_EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
_RE_TELEPHONE = re.compile(r"^\+?[0-9 ]{9,17}$")


class Client:
    def __init__(self, nom, prenom, email, telephone="", adresse="", id=None, date_inscription=None):
        self._id = id
        self._comptes = []
        self.nom = nom              # passe par les setters -> validation
        self.prenom = prenom
        self.email = email
        self.telephone = telephone
        self.adresse = adresse
        self._date_inscription = date_inscription or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # ------------------------------------------------------------ propriétés
    @property
    def id(self):
        return self._id

    @property
    def nom(self):
        return self._nom

    @nom.setter
    def nom(self, valeur):
        self._nom = self._valider_nom(valeur, "nom").upper()

    @property
    def prenom(self):
        return self._prenom

    @prenom.setter
    def prenom(self, valeur):
        self._prenom = self._valider_nom(valeur, "prénom").title()

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, valeur):
        valeur = (valeur or "").strip().lower()
        if not _RE_EMAIL.match(valeur):
            raise DonneesInvalidesErreur("L'adresse email n'est pas valide (exemple : nom@domaine.dz).")
        self._email = valeur

    @property
    def telephone(self):
        return self._telephone

    @telephone.setter
    def telephone(self, valeur):
        valeur = (valeur or "").strip()
        if valeur and not _RE_TELEPHONE.match(valeur):
            raise DonneesInvalidesErreur("Le numéro de téléphone doit contenir entre 9 et 15 chiffres.")
        self._telephone = valeur

    @property
    def adresse(self):
        return self._adresse

    @adresse.setter
    def adresse(self, valeur):
        self._adresse = (valeur or "").strip()[:200]

    @property
    def date_inscription(self):
        return self._date_inscription

    @property
    def comptes(self):
        return tuple(self._comptes)  # copie en lecture seule

    @property
    def nom_complet(self):
        return f"{self._prenom} {self._nom}"

    # -------------------------------------------------------------- méthodes
    @staticmethod
    def _valider_nom(valeur, champ):
        valeur = (valeur or "").strip()
        if len(valeur) < 2 or len(valeur) > 50:
            raise DonneesInvalidesErreur(f"Le {champ} doit contenir entre 2 et 50 caractères.")
        if not re.match(r"^[A-Za-zÀ-ÿ' -]+$", valeur):
            raise DonneesInvalidesErreur(f"Le {champ} ne doit contenir que des lettres.")
        return valeur

    def attribuer_id(self, identifiant):
        self._id = identifiant

    def ajouter_compte(self, compte):
        if compte not in self._comptes:
            self._comptes.append(compte)

    def solde_total(self):
        return sum((c.solde for c in self._comptes), Decimal("0.00"))

    def modifier(self, **champs):
        """Modifie les informations autorisées (validation via les setters)."""
        for champ in ("nom", "prenom", "email", "telephone", "adresse"):
            if champ in champs and champs[champ] is not None:
                setattr(self, champ, champs[champ])

    @classmethod
    def depuis_ligne(cls, ligne):
        return cls(id=ligne["id"], nom=ligne["nom"], prenom=ligne["prenom"], email=ligne["email"],
                   telephone=ligne["telephone"], adresse=ligne["adresse"],
                   date_inscription=ligne["date_inscription"])

    def to_dict(self, avec_comptes=False):
        donnees = {
            "id": self._id, "nom": self._nom, "prenom": self._prenom,
            "nom_complet": self.nom_complet, "email": self._email,
            "telephone": self._telephone, "adresse": self._adresse,
            "date_inscription": self._date_inscription,
            "nombre_comptes": len(self._comptes),
            "solde_total": f"{self.solde_total():.2f}",
        }
        if avec_comptes:
            donnees["comptes"] = [c.to_dict() for c in self._comptes]
        return donnees

    def __repr__(self):
        return f"Client({self._id}, {self.nom_complet})"
