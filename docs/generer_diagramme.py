"""Génère le diagramme de classes UML (docs/diagramme_classes.svg).
Usage : python docs/generer_diagramme.py"""
from pathlib import Path
from xml.sax.saxutils import escape

L = 18          # hauteur de ligne
ENTETE = 34
POLICE = "Consolas, 'Cascadia Code', monospace"

BOITES = {
    "Banque": dict(x=40, y=40, w=340, stereo=None, attrs=["- nom : str", "- _depot : DepotSQL"], meths=[
        "+ ajouter_client(...) : Client", "+ modifier_client(id, **champs)", "+ obtenir_client(id) : Client",
        "+ rechercher_clients(terme) : list", "+ creer_compte(client_id, type, ...)", "+ associer_compte(compte_id, client_id)",
        "+ deposer(compte_id, montant) : Transaction", "+ retirer(compte_id, montant) : Transaction",
        "+ virer(source, dest, montant) : tuple", "+ historique(filtres) : list", "+ statistiques(compte_id) : dict"]),
    "DepotSQL": dict(x=440, y=40, w=330, stereo=None, attrs=["- _cx : sqlite3.Connection", "- _profondeur : int"], meths=[
        "+ transaction() «contextmanager»", "+ inserer_client(c) / maj_client(c)", "+ inserer_compte(...) / maj_solde(...)",
        "+ inserer_operation(t, ...)", "+ rechercher_clients(terme)", "+ operations(compte, type, dates)",
        "+ totaux_par_type() / stats_mensuelles()", "+ resume_global() / top_clients()"]),
    "procedural": dict(x=830, y=40, w=262, stereo="«module» Partie B", attrs=None, meths=[
        "+ verifierMontant(montant)", "+ calculerSolde(solde, ops)", "+ effectuerDepot(solde, m)",
        "+ effectuerRetrait(solde, m, dec)", "+ calculerTotalOperations(ops)", "+ enCentimes() / depuisCentimes()",
        "  ↳ s'appuie sur imperatif.py (A)"]),
    "fonctionnel": dict(x=1110, y=40, w=275, stereo="«module» Partie D", attrs=None, meths=[
        "+ filtrer_par_type()  [filter]", "+ filtrer_par_periode() [filter]", "+ transformer_pour_affichage() [map]",
        "+ somme_montants()  [reduce]", "+ totaux_par_type() [reduce]", "+ statistiques(ops)", "+ calculer_frais(ops, type)"]),
    "Client": dict(x=40, y=400, w=300, stereo=None, attrs=[
        "- _id : int", "- _nom : str", "- _prenom : str", "- _email : str", "- _telephone : str", "- _adresse : str",
        "- _comptes : list[CompteBancaire]"], meths=[
        "+ nom_complet : str «property»", "+ ajouter_compte(compte)", "+ solde_total() : Decimal", "+ modifier(**champs)",
        "+ to_dict() : dict"]),
    "CompteBancaire": dict(x=470, y=380, w=390, stereo="«abstract»", attrs=[
        "- _id : int", "- _numero : str", "- _client_id : int", "- __solde : Decimal  (privé)", "- _date_creation : str"], meths=[
        "+ solde : Decimal «property, lecture seule»", "+ deposer(montant) : Transaction", "+ retirer(montant) : Transaction",
        "+ crediter_virement(montant) : Transaction", "+ regle_retrait(montant) «abstract»", "+ montant_disponible() «abstract»",
        "+ description_regles() «abstract»", "+ depuis_ligne(ligne) «fabrique»", "+ to_dict() : dict"]),
    "Transaction": dict(x=990, y=400, w=330, stereo=None, attrs=[
        "- _id : int", "- _compte_id : int", "- _type : TypeOperation", "- _montant : Decimal", "- _solde_apres : Decimal",
        "- _libelle : str", "- _date : datetime", "- _compte_lie_id : int", "- _reference : str"], meths=[
        "+ depuis_ligne(ligne) : Transaction", "+ to_dict() : dict"]),
    "CompteCourant": dict(x=380, y=820, w=290, stereo=None, attrs=["- _decouvert_autorise : Decimal"], meths=[
        "+ regle_retrait(m)  : solde+découvert", "+ montant_disponible()", "+ description_regles()", "+ to_dict()"]),
    "CompteEpargne": dict(x=700, y=820, w=340, stereo=None, attrs=["- _taux_interet : Decimal", "- _plafond_retrait : Decimal"], meths=[
        "+ regle_retrait(m) : plafond, sans découvert", "+ montant_disponible()", "+ calculer_interets() : Decimal", "+ to_dict()"]),
    "TypeOperation": dict(x=1080, y=820, w=240, stereo="«enumeration»", attrs=["DEPOT", "RETRAIT", "VIREMENT_EMIS", "VIREMENT_RECU"], meths=None),
    "BanqueErreur": dict(x=40, y=820, w=300, stereo="«exception»", attrs=None, meths=[
        "◁ DonneesInvalidesErreur", "◁ MontantInvalideErreur", "◁ SoldeInsuffisantErreur",
        "◁ VirementInvalideErreur", "◁ ClientIntrouvableErreur", "◁ CompteIntrouvableErreur"]),
}

COULEURS = {"Banque": "#1d4ed8", "DepotSQL": "#b91c1c", "procedural": "#047857", "fonctionnel": "#b45309",
            "Client": "#1d4ed8", "CompteBancaire": "#6d28d9", "Transaction": "#1d4ed8", "CompteCourant": "#6d28d9",
            "CompteEpargne": "#6d28d9", "TypeOperation": "#475467", "BanqueErreur": "#475467"}


def hauteur(b):
    h = ENTETE + (16 if b["stereo"] else 0)
    for section in (b["attrs"], b["meths"]):
        if section is not None:
            h += len(section) * L + 12
    return h


def boite(nom, b):
    x, y, w = b["x"], b["y"], b["w"]
    h = b["h"] = hauteur(b)
    c = COULEURS[nom]
    out = [f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="{c}" stroke-width="1.6"/>']
    hh = ENTETE + (16 if b["stereo"] else 0)
    out.append(f'<path d="M{x},{y + 8} a8,8 0 0 1 8,-8 h{w - 16} a8,8 0 0 1 8,8 v{hh - 8} h{-w} z" fill="{c}"/>')
    ty = y + 22
    if b["stereo"]:
        out.append(f'<text x="{x + w / 2}" y="{ty - 3}" text-anchor="middle" class="stereo">{escape(b["stereo"])}</text>')
        ty += 16
    style = ' font-style="italic"' if b["stereo"] == "«abstract»" else ""
    out.append(f'<text x="{x + w / 2}" y="{ty}" text-anchor="middle" class="nom"{style}>{escape(nom)}</text>')
    cy = y + hh
    for section in (b["attrs"], b["meths"]):
        if section is None:
            continue
        if cy > y + hh:
            out.append(f'<line x1="{x}" x2="{x + w}" y1="{cy}" y2="{cy}" stroke="{c}" stroke-width="1"/>')
        for i, ligne in enumerate(section):
            italique = ' font-style="italic"' if "«abstract»" in ligne else ""
            out.append(f'<text x="{x + 10}" y="{cy + 18 + i * L}" class="membre"{italique}>{escape(ligne)}</text>')
        cy += len(section) * L + 12
    out.append("</g>")
    return "\n".join(out)


def main():
    corps = [boite(n, b) for n, b in BOITES.items()]
    B = {n: dict(b, bas=b["y"] + b["h"], cx=b["x"] + b["w"] / 2, droite=b["x"] + b["w"]) for n, b in BOITES.items()}
    liens = []

    def texte(x, y, t, ancre="middle"):
        liens.append(f'<text x="{x}" y="{y}" text-anchor="{ancre}" class="lien">{escape(t)}</text>')

    # Composition Banque ◆— DepotSQL
    y = 70
    liens.append(f'<path d="M{B["Banque"]["droite"]},{y} l12,-6 l12,6 l-12,6 z" fill="#1f2937"/>')
    liens.append(f'<line x1="{B["Banque"]["droite"] + 24}" y1="{y}" x2="{B["DepotSQL"]["x"]}" y2="{y}" class="trait"/>')
    texte(410, y - 10, "1")
    # Banque — Client (gère)
    liens.append(f'<line x1="150" y1="{B["Banque"]["bas"]}" x2="150" y2="{B["Client"]["y"]}" class="trait" marker-end="url(#fleche)"/>')
    texte(160, B["Banque"]["bas"] + 20, "gère", "start"); texte(160, B["Client"]["y"] - 8, "0..*", "start")
    # Banque — CompteBancaire (gère)
    liens.append(f'<polyline points="300,{B["Banque"]["bas"]} 300,355 560,355 560,{B["CompteBancaire"]["y"]}" class="trait" fill="none" marker-end="url(#fleche)"/>')
    texte(430, 349, "gère"); texte(570, B["CompteBancaire"]["y"] - 8, "0..*", "start")
    # Client 1 — 0..* CompteBancaire
    y = 500
    liens.append(f'<line x1="{B["Client"]["droite"]}" y1="{y}" x2="{B["CompteBancaire"]["x"]}" y2="{y}" class="trait"/>')
    texte(352, y - 8, "1", "start"); texte(405, y + 18, "possède"); texte(462, y - 8, "0..*", "end")
    # CompteBancaire 1 — 0..* Transaction
    y = 500
    liens.append(f'<line x1="{B["CompteBancaire"]["droite"]}" y1="{y}" x2="{B["Transaction"]["x"]}" y2="{y}" class="trait" marker-end="url(#fleche)"/>')
    texte(872, y - 8, "1", "start"); texte(925, y + 18, "génère"); texte(982, y - 8, "0..*", "end")
    # Transaction -> TypeOperation
    liens.append(f'<line x1="1200" y1="{B["Transaction"]["bas"]}" x2="1200" y2="{B["TypeOperation"]["y"]}" class="trait" marker-end="url(#fleche)"/>')
    texte(1210, (B["Transaction"]["bas"] + B["TypeOperation"]["y"]) / 2, "type", "start")
    # Héritage
    cb = B["CompteBancaire"]; jonction = cb["bas"] + 50
    liens.append(f'<path d="M{cb["cx"]},{cb["bas"]} l-11,18 h22 z" fill="#fff" stroke="#1f2937" stroke-width="1.6"/>')
    liens.append(f'<line x1="{cb["cx"]}" y1="{cb["bas"] + 18}" x2="{cb["cx"]}" y2="{jonction}" class="trait"/>')
    cc, ce = B["CompteCourant"], B["CompteEpargne"]
    liens.append(f'<polyline points="{cc["cx"]},{cc["y"]} {cc["cx"]},{jonction} {ce["cx"]},{jonction} {ce["cx"]},{ce["y"]}" class="trait" fill="none"/>')
    texte(cb["cx"] + 10, cb["bas"] + 42, "hérite de (polymorphisme de regle_retrait)", "start")
    # Dépendances
    liens.append(f'<polyline points="780,{cb["y"]} 780,330 960,330 960,{B["procedural"]["bas"]}" class="pointille" fill="none" marker-end="url(#fleche)"/>')
    texte(870, 324, "«utilise»")
    fb, yh = B["fonctionnel"], B["DepotSQL"]["bas"] + 20
    liens.append(f'<polyline points="{fb["cx"]},{fb["bas"]} {fb["cx"]},{yh} 410,{yh} 410,{B["Banque"]["y"] + 220} {B["Banque"]["droite"]},{B["Banque"]["y"] + 220}" class="pointille" fill="none" marker-end="url(#fleche)"/>')
    texte(1100, B["DepotSQL"]["bas"] + 14, "«utilise» (statistiques, frais)")
    liens.append(f'<polyline points="{B["Banque"]["x"]},{B["Banque"]["y"] + 270} 22,{B["Banque"]["y"] + 270} 22,{B["BanqueErreur"]["y"] + 40} {B["BanqueErreur"]["x"]},{B["BanqueErreur"]["y"] + 40}" class="pointille" fill="none" marker-end="url(#fleche)"/>')
    texte(28, B["BanqueErreur"]["y"] - 10, "«lève»", "start")

    hauteur_totale = max(b["y"] + b["h"] for b in BOITES.values()) + 60
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 {hauteur_totale}" width="1400" height="{hauteur_totale}" font-family="{POLICE}">
<defs><marker id="fleche" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse">
<path d="M0,0 L10,5 L0,10" fill="none" stroke="#1f2937" stroke-width="1.5"/></marker></defs>
<style>
.nom {{ font: bold 15px {POLICE}; fill: #fff; }}
.stereo {{ font: 11.5px {POLICE}; fill: #e5e7eb; }}
.membre {{ font: 12.5px {POLICE}; fill: #111827; }}
.lien {{ font: italic 12px {POLICE}; fill: #374151; }}
.trait {{ stroke: #1f2937; stroke-width: 1.5; }}
.pointille {{ stroke: #6b7280; stroke-width: 1.4; stroke-dasharray: 6 5; }}
</style>
<rect width="100%" height="100%" fill="#ffffff"/>
<text x="700" y="{hauteur_totale - 22}" text-anchor="middle" style="font: 13px {POLICE}; fill: #6b7280">BankServices — Diagramme de classes UML (backend/poo, backend/donnees, backend/paradigmes)</text>
{chr(10).join(liens)}
{chr(10).join(corps)}
</svg>'''
    sortie = Path(__file__).with_name("diagramme_classes.svg")
    sortie.write_text(svg, encoding="utf-8")
    print(f"Diagramme écrit : {sortie} (1400x{hauteur_totale})")


if __name__ == "__main__":
    main()
