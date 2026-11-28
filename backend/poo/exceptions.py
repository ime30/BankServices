"""Hiérarchie d'exceptions métier (héritage) : chaque erreur porte un message
compréhensible affiché tel quel à l'utilisateur, et un code HTTP."""


class BanqueErreur(Exception):
    code_http = 400

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class DonneesInvalidesErreur(BanqueErreur):
    code_http = 422


class MontantInvalideErreur(BanqueErreur):
    code_http = 422


class SoldeInsuffisantErreur(BanqueErreur):
    code_http = 409


class VirementInvalideErreur(BanqueErreur):
    code_http = 422


class ClientIntrouvableErreur(BanqueErreur):
    code_http = 404


class CompteIntrouvableErreur(BanqueErreur):
    code_http = 404
