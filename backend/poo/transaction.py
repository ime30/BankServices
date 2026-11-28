"""Classe Transaction : une opération bancaire validée (objet immuable après création)."""
from datetime import datetime
from decimal import Decimal
from enum import Enum

from backend.paradigmes.procedural import depuisCentimes


class TypeOperation(str, Enum):
    DEPOT = "DEPOT"
    RETRAIT = "RETRAIT"
    VIREMENT_EMIS = "VIREMENT_EMIS"
    VIREMENT_RECU = "VIREMENT_RECU"

    @property
    def est_credit(self):
        return self in (TypeOperation.DEPOT, TypeOperation.VIREMENT_RECU)


class Transaction:
    def __init__(self, compte_id, type_operation, montant, solde_apres, libelle=None,
                 date=None, compte_lie_id=None, reference=None, id=None):
        self._id = id
        self._compte_id = compte_id
        self._type = TypeOperation(type_operation)
        self._montant = Decimal(montant)
        self._solde_apres = Decimal(solde_apres)
        self._libelle = libelle or self._libelle_par_defaut()
        self._date = date or datetime.now().replace(microsecond=0)
        self._compte_lie_id = compte_lie_id
        self._reference = reference

    # --- accesseurs en lecture seule (encapsulation)
    id = property(lambda self: self._id)
    compte_id = property(lambda self: self._compte_id)
    type = property(lambda self: self._type)
    montant = property(lambda self: self._montant)
    solde_apres = property(lambda self: self._solde_apres)
    libelle = property(lambda self: self._libelle)
    date = property(lambda self: self._date)
    compte_lie_id = property(lambda self: self._compte_lie_id)
    reference = property(lambda self: self._reference)

    def attribuer_id(self, identifiant):
        if self._id is not None:
            raise ValueError("L'identifiant de la transaction est déjà attribué.")
        self._id = identifiant

    def _libelle_par_defaut(self):
        return {
            TypeOperation.DEPOT: "Dépôt d'espèces",
            TypeOperation.RETRAIT: "Retrait d'espèces",
            TypeOperation.VIREMENT_EMIS: "Virement émis",
            TypeOperation.VIREMENT_RECU: "Virement reçu",
        }[self._type]

    @classmethod
    def depuis_ligne(cls, ligne):
        return cls(
            id=ligne["id"], compte_id=ligne["compte_id"], type_operation=ligne["type"],
            montant=depuisCentimes(ligne["montant_centimes"]),
            solde_apres=depuisCentimes(ligne["solde_apres_centimes"]),
            libelle=ligne["libelle"], date=datetime.fromisoformat(ligne["date_operation"]),
            compte_lie_id=ligne["compte_lie_id"], reference=ligne["reference"],
        )

    def to_dict(self):
        return {
            "id": self._id,
            "compte_id": self._compte_id,
            "type": self._type.value,
            "montant": f"{self._montant:.2f}",
            "solde_apres": f"{self._solde_apres:.2f}",
            "libelle": self._libelle,
            "date": self._date.isoformat(sep=" "),
            "compte_lie_id": self._compte_lie_id,
            "reference": self._reference,
        }

    def __repr__(self):
        return f"Transaction({self._type.value}, {self._montant:.2f} DA, compte={self._compte_id})"
