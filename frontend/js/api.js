/** Client HTTP de l'API REST (fetch asynchrone). Les erreurs du serveur sont
 *  transformées en Error dont le message est directement affichable. */
async function requete(methode, url, corps) {
  let reponse;
  try {
    reponse = await fetch(url, {
      method: methode,
      headers: corps ? { 'Content-Type': 'application/json' } : {},
      body: corps ? JSON.stringify(corps) : undefined,
    });
  } catch {
    throw new Error('Impossible de joindre le serveur. Vérifiez que l\'application est démarrée (python run.py).');
  }
  const donnees = await reponse.json().catch(() => ({}));
  if (!reponse.ok) {
    throw new Error(donnees.detail || `Erreur inattendue du serveur (${reponse.status}).`);
  }
  return donnees;
}

const parametres = (objet = {}) => {
  const p = new URLSearchParams(Object.entries(objet).filter(([, v]) => v !== undefined && v !== null && v !== ''));
  const texte = p.toString();
  return texte ? `?${texte}` : '';
};

export const api = {
  sante: () => requete('GET', '/api/sante'),
  clients: (q) => requete('GET', `/api/clients${parametres({ q })}`),
  client: (id) => requete('GET', `/api/clients/${id}`),
  ajouterClient: (donnees) => requete('POST', '/api/clients', donnees),
  modifierClient: (id, donnees) => requete('PUT', `/api/clients/${id}`, donnees),
  comptes: (filtres) => requete('GET', `/api/comptes${parametres(filtres)}`),
  compte: (id) => requete('GET', `/api/comptes/${id}`),
  solde: (id) => requete('GET', `/api/comptes/${id}/solde`),
  creerCompte: (donnees) => requete('POST', '/api/comptes', donnees),
  associerCompte: (id, clientId) => requete('PUT', `/api/comptes/${id}/client`, { client_id: clientId }),
  frais: (id) => requete('GET', `/api/comptes/${id}/frais`),
  operations: (filtres) => requete('GET', `/api/operations${parametres(filtres)}`),
  deposer: (donnees) => requete('POST', '/api/operations/depot', donnees),
  retirer: (donnees) => requete('POST', '/api/operations/retrait', donnees),
  virer: (donnees) => requete('POST', '/api/operations/virement', donnees),
  statistiques: (filtres) => requete('GET', `/api/statistiques${parametres(filtres)}`),
  simulerRetrait: (donnees) => requete('POST', '/api/simulation/retrait', donnees),
};
