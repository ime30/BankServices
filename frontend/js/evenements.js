/**
 * PARTIE F — Programmation événementielle
 * ---------------------------------------
 * Bus d'événements applicatif (patron Publication / Abonnement).
 * Les composants ne s'appellent pas directement : ils PUBLIENT un événement
 * (« operation:reussie ») et tous les ABONNÉS réagissent (notification,
 * actualisation du solde, de l'historique, du tableau de bord...).
 *
 * Événements utilisés :
 *   notification        { type: 'succes'|'erreur'|'info', message }
 *   operation:reussie   { type, reponse }
 *   operation:refusee   { type, message }
 *   client:enregistre   { client }
 *   compte:cree         { compte }
 *   donnees:modifiees   {}   (invalide les vues à rafraîchir)
 */
export class BusEvenements {
  #abonnes = new Map();

  on(nom, gestionnaire) {
    if (!this.#abonnes.has(nom)) this.#abonnes.set(nom, new Set());
    this.#abonnes.get(nom).add(gestionnaire);
    return () => this.off(nom, gestionnaire); // fonction de désabonnement
  }

  off(nom, gestionnaire) {
    this.#abonnes.get(nom)?.delete(gestionnaire);
  }

  emit(nom, donnees = {}) {
    (this.#abonnes.get(nom) ?? []).forEach((gestionnaire) => {
      try { gestionnaire(donnees); } catch (e) { console.error(`[bus] ${nom}`, e); }
    });
  }
}

export const bus = new BusEvenements();

/** Retarde l'exécution d'un gestionnaire (utile pour l'événement « input » de la recherche). */
export const anti_rebond = (fonction, delai = 250) => {
  let minuteur;
  return (...args) => {
    clearTimeout(minuteur);
    minuteur = setTimeout(() => fonction(...args), delai);
  };
};
