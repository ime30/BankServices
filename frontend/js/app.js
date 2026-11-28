/**
 * BankServices — application Web monopage.
 *
 * PARTIE F — Programmation événementielle : tout le fonctionnement est piloté
 * par des événements : navigation (hashchange), clics (click), saisie (input),
 * sélection (change), soumission de formulaires (submit), clavier (keydown),
 * minuteur (setInterval) et événements applicatifs du bus (operation:reussie...).
 * Aucune boucle principale : le programme attend et RÉAGIT aux actions.
 */
import { api } from './api.js';
import { anti_rebond, bus } from './evenements.js';
import * as F from './fonctionnel.js';
import {
  Badge, BadgeTypeCompte, BadgeTypeOperation, Bouton, Carte, CarteStat, Formulaire, h,
  hydraterIcones, Icone, Identite, Message, Squelette, Tableau, Avatar,
} from './composants.js';
import { Anneau, Courbe, Histogramme, libelleMois } from './graphiques.js';

const contenu = document.getElementById('contenu');
const COULEURS = { depot: '#10b981', retrait: '#ef4444', recu: '#8b5cf6', emis: '#f59e0b', courant: '#2563eb', epargne: '#10b981' };

// =====================================================================
// Abonnements globaux au bus d'événements
// =====================================================================
function afficherNotification({ type = 'info', message }) {
  const toast = h('div', { class: ['toast', type], role: 'alert' },
    Icone(type === 'succes' ? 'succes' : type === 'erreur' ? 'erreur' : 'info'), h('div', {}, message));
  document.getElementById('notifications').append(toast);
  setTimeout(() => { toast.classList.add('sortie'); toast.addEventListener('animationend', () => toast.remove()); }, 4500);
}
bus.on('notification', afficherNotification);
bus.on('operation:reussie', ({ reponse }) => { afficherNotification({ type: 'succes', message: reponse.message }); bus.emit('donnees:modifiees'); });
bus.on('operation:refusee', ({ message }) => afficherNotification({ type: 'erreur', message }));
bus.on('client:enregistre', ({ message }) => { afficherNotification({ type: 'succes', message }); bus.emit('donnees:modifiees'); });
bus.on('compte:cree', ({ message }) => { afficherNotification({ type: 'succes', message }); bus.emit('donnees:modifiees'); });

// Abonnements limités à la page affichée (supprimés à chaque navigation)
let abonnementsPage = [];
const ecouterPage = (nom, gestionnaire) => abonnementsPage.push(bus.on(nom, gestionnaire));

// =====================================================================
// Fenêtre modale
// =====================================================================
const modale = document.getElementById('modale');
function ouvrirModale(titre, corps) {
  document.getElementById('modale-titre').textContent = titre;
  document.getElementById('modale-corps').replaceChildren(corps);
  modale.hidden = false;
  setTimeout(() => modale.querySelector('input, select')?.focus(), 50);
}
function fermerModale() { modale.hidden = true; }
modale.querySelectorAll('[data-fermer-modale]').forEach((el) => el.addEventListener('click', fermerModale));
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !modale.hidden) fermerModale(); });

// =====================================================================
// Petits composants métier
// =====================================================================
const Montant = (valeur, signe) => {
  const centimes = F.versCentimes(valeur);
  return h('span', { class: ['montant', centimes < 0 && 'debit'] }, (signe && centimes > 0 ? '+' : '') + F.formaterCentimes(centimes));
};
const lienClient = (id, nom) => h('a', { href: `#/clients/${id}` }, nom);
const dateCourte = (texte) => texte ? new Date(texte.replace(' ', 'T')).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' }) : '—';

const CarteBancaire = (compte, avecActions = true) =>
  h('div', { class: ['carte-bancaire', compte.type === 'EPARGNE' && 'epargne'] },
    h('div', { class: 'type' }, compte.type === 'EPARGNE' ? 'Compte épargne' : 'Compte courant'),
    h('div', { class: 'numero' }, compte.numero),
    h('div', { class: 'solde' }, F.formaterMontant(compte.solde)),
    h('div', { class: 'details' }, `Disponible : ${F.formaterMontant(compte.montant_disponible)}`),
    avecActions && h('div', { class: 'actions' },
      h('a', { href: `#/comptes/${compte.id}` }, 'Détails'),
      h('a', { href: `#/operations?compte=${compte.id}` }, 'Opérer'),
      h('a', { href: `#/historique?compte=${compte.id}` }, 'Historique')));

const colonnesOperations = (avecCompte = true) => [
  { titre: 'Date', rendu: (op) => h('div', {}, h('div', {}, op.jour), h('small', { class: 'attenue' }, op.heure)) },
  avecCompte && { titre: 'Compte', rendu: (op) => h('div', {}, h('a', { class: 'mono', href: `#/comptes/${op.compte_id}` }, op.numero_compte), h('div', {}, h('small', { class: 'attenue' }, op.titulaire))) },
  { titre: 'Type', rendu: (op) => BadgeTypeOperation(op.type, op.libelleType) },
  { titre: 'Libellé', rendu: (op) => h('div', {}, op.libelle, op.reference && h('div', {}, h('small', { class: 'attenue mono' }, op.reference))) },
  { titre: 'Montant', classe: 'droite', rendu: (op) => h('span', { class: ['montant', op.sens] }, op.montantSigne) },
  { titre: 'Solde après', classe: 'droite', rendu: (op) => Montant(op.solde_apres) },
].filter(Boolean);

const optionsComptes = (comptes, vide = 'Sélectionnez un compte') => [
  { valeur: '', libelle: vide },
  ...comptes.map((c) => ({ valeur: c.id, libelle: `${c.numero} — ${c.titulaire} (${F.formaterMontant(c.solde)})` })),
];

// =====================================================================
// Formulaires (décrits de façon déclarative)
// =====================================================================
const CHAMPS_CLIENT = [
  { nom: 'nom', label: 'Nom', requis: true, colonne: true, placeholder: 'Benali' },
  { nom: 'prenom', label: 'Prénom', requis: true, colonne: true, placeholder: 'Amina' },
  { nom: 'email', label: 'Email', type: 'email', requis: true, colonne: true, placeholder: 'nom@exemple.dz' },
  { nom: 'telephone', label: 'Téléphone', type: 'tel', colonne: true, placeholder: '0550 12 34 56' },
  { nom: 'adresse', label: 'Adresse', type: 'textarea', placeholder: 'Rue, ville' },
];

function ouvrirFormulaireClient(client) {
  ouvrirModale(client ? `Modifier — ${client.nom_complet}` : 'Nouveau client', Formulaire({
    champs: CHAMPS_CLIENT,
    valeurs: client ?? {},
    libelleBouton: client ? 'Enregistrer les modifications' : 'Ajouter le client',
    surSoumission: async (donnees) => {
      const reponse = client ? await api.modifierClient(client.id, donnees) : await api.ajouterClient(donnees);
      fermerModale();
      bus.emit('client:enregistre', reponse);
      if (!client) location.hash = `#/clients/${reponse.client.id}`;
    },
  }));
}

async function ouvrirFormulaireCompte(clientId) {
  const clients = await api.clients();
  ouvrirModale('Ouvrir un compte bancaire', Formulaire({
    valeurs: { client_id: clientId ?? '', type: 'COURANT', taux_interet: '2.50', plafond_retrait: '100000' },
    champs: [
      { nom: 'client_id', label: 'Titulaire', type: 'select', requis: true,
        options: [{ valeur: '', libelle: 'Choisir un client' }, ...clients.map((c) => ({ valeur: c.id, libelle: `${c.nom_complet} — ${c.email}` }))] },
      { nom: 'type', label: 'Type de compte', type: 'select', requis: true, colonne: true,
        options: [{ valeur: 'COURANT', libelle: 'Compte courant' }, { valeur: 'EPARGNE', libelle: 'Compte épargne' }] },
      { nom: 'solde_initial', label: 'Dépôt initial (DA)', type: 'number', min: 0, step: '0.01', colonne: true, placeholder: '0.00' },
      { nom: 'decouvert_autorise', label: 'Découvert autorisé (DA)', type: 'number', min: 0, step: '0.01', placeholder: '0.00',
        aide: 'Règle de retrait du compte courant : solde + découvert.', visibleSi: (v) => v.type === 'COURANT' },
      { nom: 'taux_interet', label: 'Taux d\'intérêt (%)', type: 'number', min: 0, max: 10, step: '0.01', colonne: true, visibleSi: (v) => v.type === 'EPARGNE' },
      { nom: 'plafond_retrait', label: 'Plafond par retrait (DA)', type: 'number', min: 1, step: '0.01', colonne: true, visibleSi: (v) => v.type === 'EPARGNE',
        aide: 'Pas de découvert sur un compte épargne.' },
    ],
    libelleBouton: 'Créer le compte',
    surSoumission: async (d) => {
      const corps = { client_id: Number(d.client_id), type: d.type, solde_initial: d.solde_initial || 0 };
      if (d.type === 'COURANT') corps.decouvert_autorise = d.decouvert_autorise || 0;
      else Object.assign(corps, { taux_interet: d.taux_interet, plafond_retrait: d.plafond_retrait });
      const reponse = await api.creerCompte(corps);
      fermerModale();
      bus.emit('compte:cree', reponse);
    },
  }));
}

// =====================================================================
// PAGE — Tableau de bord
// =====================================================================
async function pageTableauDeBord() {
  const [stats, recentes] = await Promise.all([api.statistiques(), api.operations({ limite: 7 })]);
  const { resume, totaux } = stats;
  const parMois = stats.par_mois.slice(-6);
  const encours = stats.repartition_comptes;
  const totalEncours = encours.reduce((acc, r) => acc + F.versCentimes(r.encours), 0);
  const maxTop = Math.max(1, ...stats.top_clients.map((c) => F.versCentimes(c.encours)));

  ecouterPage('donnees:modifiees', () => naviguer());
  return h('div', { class: 'pile' },
    h('div', { class: 'grille grille-4' },
      CarteStat({ titre: 'Clients', valeur: resume.nombre_clients, sous: `${resume.nombre_comptes} comptes ouverts`, icone: 'clients' }),
      CarteStat({ titre: 'Encours total', valeur: F.formaterMontant(resume.encours), sous: 'Somme des soldes', icone: 'portefeuille', variante: 'violet' }),
      CarteStat({ titre: 'Total des dépôts', valeur: F.formaterMontant(totaux.total_depots), sous: `${resume.nombre_operations} opérations enregistrées`, icone: 'depot', variante: 'succes' }),
      CarteStat({ titre: 'Total des retraits', valeur: F.formaterMontant(totaux.total_retraits), sous: `${resume.operations_du_mois} opérations ce mois-ci`, icone: 'retrait', variante: 'danger' })),
    h('div', { class: 'grille grille-2-1' },
      Carte({ titre: 'Flux mensuels', description: 'Six derniers mois — agrégation SQL (vue v_stats_mensuelles)',
        actions: Bouton({ texte: 'Statistiques', petit: true, href: '#/statistiques' }),
        corps: Histogramme({ categories: parMois.map((m) => m.mois), series: [
          { nom: 'Dépôts', couleur: COULEURS.depot, valeurs: parMois.map((m) => F.versCentimes(m.depots)) },
          { nom: 'Retraits', couleur: COULEURS.retrait, valeurs: parMois.map((m) => F.versCentimes(m.retraits)) },
          { nom: 'Virements', couleur: COULEURS.recu, valeurs: parMois.map((m) => F.versCentimes(m.virements_emis)) },
        ] }) }),
      Carte({ titre: 'Répartition de l\'encours', description: 'Par type de compte',
        corps: Anneau({ centre: F.formaterCompact(totalEncours) + ' DA', sousCentre: 'encours',
          segments: encours.map((r) => ({ libelle: `${r.type === 'COURANT' ? 'Courants' : 'Épargne'} (${r.nombre})`,
            valeur: F.versCentimes(r.encours), couleur: r.type === 'COURANT' ? COULEURS.courant : COULEURS.epargne, texte: F.formaterMontant(r.encours) })) }) })),
    h('div', { class: 'grille grille-2-1' },
      Carte({ titre: 'Dernières opérations', sansMarge: true,
        actions: Bouton({ texte: 'Tout l\'historique', petit: true, href: '#/historique' }),
        corps: Tableau({ colonnes: colonnesOperations(), lignes: F.transformerPourAffichage(recentes) }) }),
      Carte({ titre: 'Principaux clients', description: 'Classés par encours',
        corps: h('div', { class: 'liste-top' }, stats.top_clients.map((c) => h('div', { class: 'pile', style: { gap: '6px' } },
          h('div', { class: 'identite' }, h('div', { class: 'identite' }, Avatar(c.titulaire), h('div', {}, lienClient(c.id, c.titulaire), h('small', {}, `${c.nombre_comptes} compte(s)`))),
            h('b', { class: 'montant' }, F.formaterMontant(c.encours))),
          h('div', { class: 'barre-progression' }, h('span', { style: { width: `${(F.versCentimes(c.encours) / maxTop) * 100}%` } }))))) })));
}

// =====================================================================
// PAGE — Clients
// =====================================================================
async function pageClients() {
  const zoneTableau = h('div', {}, Squelette(1));
  const champRecherche = h('input', { type: 'search', placeholder: 'Rechercher : nom, email, téléphone, n° de compte…', 'aria-label': 'Rechercher un client' });

  const charger = async () => {
    const clients = await api.clients(champRecherche.value);
    zoneTableau.replaceChildren(Tableau({
      lignes: clients,
      vide: 'Aucun client ne correspond à cette recherche.',
      surClicLigne: (c) => { location.hash = `#/clients/${c.id}`; },
      colonnes: [
        { titre: 'Client', rendu: (c) => Identite(c.nom_complet, c.email) },
        { titre: 'Téléphone', rendu: (c) => c.telephone || '—' },
        { titre: 'Adresse', rendu: (c) => h('small', {}, c.adresse || '—') },
        { titre: 'Comptes', classe: 'centre', rendu: (c) => Badge(String(c.nombre_comptes), c.nombre_comptes ? 'primaire' : '') },
        { titre: 'Solde total', classe: 'droite', rendu: (c) => Montant(c.solde_total) },
        { titre: '', classe: 'droite', rendu: (c) => h('div', { class: 'ligne', style: { justifyContent: 'flex-end' } },
          Bouton({ texte: 'Fiche', petit: true, href: `#/clients/${c.id}` }),
          Bouton({ texte: 'Modifier', icone: 'modifier', petit: true, onClick: () => ouvrirFormulaireClient(c) })) },
      ],
    }));
    compteur.textContent = `${clients.length} client(s)`;
  };
  const compteur = h('span', { class: 'badge' });

  // ÉVÉNEMENT « input » : recherche en direct (avec anti-rebond)
  champRecherche.addEventListener('input', anti_rebond(() => charger().catch((e) => bus.emit('notification', { type: 'erreur', message: e.message }))));
  ecouterPage('donnees:modifiees', charger);
  await charger();

  return Carte({
    titre: 'Liste des clients', description: 'Cliquez sur une ligne pour consulter la fiche du client',
    actions: [compteur, Bouton({ texte: 'Nouveau client', icone: 'plus', variante: 'primaire', onClick: () => ouvrirFormulaireClient() })],
    sansMarge: true,
    corps: [h('div', { style: { padding: '14px 20px', borderBottom: '1px solid var(--bordure)' } },
      h('div', { class: 'recherche' }, Icone('recherche'), champRecherche)), zoneTableau],
  });
}

// =====================================================================
// PAGE — Fiche client
// =====================================================================
async function pageFicheClient({ id }) {
  const fiche = await api.client(id);
  definirTitre(fiche.nom_complet, `Client n° ${fiche.id} — inscrit le ${dateCourte(fiche.date_inscription)}`);
  ecouterPage('donnees:modifiees', () => naviguer());

  return h('div', {},
    h('div', { class: 'fil' }, h('a', { href: '#/clients' }, 'Clients'), '/', fiche.nom_complet),
    h('div', { class: 'grille grille-1-2' },
      h('div', { class: 'pile' },
        h('section', { class: 'carte' },
          h('div', { class: 'profil' }, Avatar(fiche.nom_complet), h('h2', {}, fiche.nom_complet),
            h('a', { href: `mailto:${fiche.email}` }, fiche.email), Badge(`${fiche.nombre_comptes} compte(s)`, 'primaire')),
          h('div', { class: 'carte-corps' },
            h('div', { class: 'fiche-infos' },
              h('div', {}, h('span', {}, 'Identifiant'), h('strong', {}, `#${fiche.id}`)),
              h('div', {}, h('span', {}, 'Téléphone'), h('strong', {}, fiche.telephone || '—')),
              h('div', {}, h('span', {}, 'Adresse'), h('strong', {}, fiche.adresse || '—')),
              h('div', {}, h('span', {}, 'Inscription'), h('strong', {}, dateCourte(fiche.date_inscription))),
              h('div', {}, h('span', {}, 'Avoirs totaux'), h('strong', {}, Montant(fiche.solde_total)))),
            h('div', { class: 'grille grille-2', style: { marginTop: '18px', gap: '10px' } },
              Bouton({ texte: 'Modifier', icone: 'modifier', onClick: () => ouvrirFormulaireClient(fiche) }),
              Bouton({ texte: 'Ouvrir un compte', icone: 'plus', variante: 'primaire', onClick: () => ouvrirFormulaireCompte(fiche.id) }))))),
      h('div', { class: 'pile' },
        Carte({ titre: 'Comptes bancaires', description: 'Un client peut posséder plusieurs comptes',
          corps: fiche.comptes.length
            ? h('div', { class: 'grille grille-2' }, fiche.comptes.map((c) => CarteBancaire(c)))
            : h('div', { class: 'vide' }, 'Ce client ne possède encore aucun compte.') }),
        Carte({ titre: 'Dernières opérations', sansMarge: true,
          actions: Bouton({ texte: 'Historique complet', petit: true, href: `#/historique?client=${fiche.id}` }),
          corps: Tableau({ colonnes: colonnesOperations(), lignes: F.transformerPourAffichage(fiche.dernieres_operations), vide: 'Aucune opération.' }) }))));
}

// =====================================================================
// PAGE — Comptes
// =====================================================================
async function pageComptes() {
  let filtreType = '';
  const zone = h('div', {}, Squelette(1));
  const recherche = h('input', { type: 'search', placeholder: 'N° de compte ou titulaire…', 'aria-label': 'Rechercher un compte' });
  const puces = h('div', { class: 'puces', role: 'tablist' },
    [['', 'Tous'], ['COURANT', 'Courants'], ['EPARGNE', 'Épargne']].map(([valeur, libelle]) =>
      h('button', { class: valeur === '' ? 'actif' : '', dataset: { type: valeur }, onClick: (e) => {
        filtreType = valeur;
        puces.querySelectorAll('button').forEach((b) => b.classList.toggle('actif', b === e.currentTarget));
        charger();
      } }, libelle)));

  const charger = async () => {
    const comptes = await api.comptes({ type: filtreType, q: recherche.value });
    zone.replaceChildren(Tableau({
      lignes: comptes, vide: 'Aucun compte trouvé.',
      surClicLigne: (c) => { location.hash = `#/comptes/${c.id}`; },
      colonnes: [
        { titre: 'Numéro', rendu: (c) => h('div', {}, h('strong', { class: 'mono' }, c.numero), h('div', {}, h('small', { class: 'attenue' }, `ouvert le ${dateCourte(c.date_creation)}`))) },
        { titre: 'Titulaire', rendu: (c) => h('div', { class: 'identite' }, Avatar(c.titulaire), lienClient(c.client_id, c.titulaire)) },
        { titre: 'Type', rendu: (c) => BadgeTypeCompte(c.type) },
        { titre: 'Solde', classe: 'droite', rendu: (c) => Montant(c.solde) },
        { titre: 'Disponible', classe: 'droite', rendu: (c) => h('span', { class: 'montant attenue' }, F.formaterMontant(c.montant_disponible)) },
        { titre: 'Règle de retrait', rendu: (c) => h('small', { class: 'attenue' }, c.regles) },
        { titre: 'Op.', classe: 'centre', rendu: (c) => c.nombre_operations },
        { titre: '', classe: 'droite', rendu: (c) => Bouton({ texte: 'Opérer', petit: true, href: `#/operations?compte=${c.id}` }) },
      ],
    }));
  };
  recherche.addEventListener('input', anti_rebond(charger));
  ecouterPage('donnees:modifiees', charger);
  await charger();

  return Carte({
    titre: 'Comptes bancaires', description: 'Comptes courants et comptes épargne (héritage de CompteBancaire)', sansMarge: true,
    actions: Bouton({ texte: 'Nouveau compte', icone: 'plus', variante: 'primaire', onClick: () => ouvrirFormulaireCompte() }),
    corps: [h('div', { class: 'ligne', style: { padding: '14px 20px', borderBottom: '1px solid var(--bordure)' } },
      puces, h('div', { class: 'espace' }), h('div', { class: 'recherche' }, Icone('recherche'), recherche)), zone],
  });
}

// =====================================================================
// PAGE — Détail d'un compte
// =====================================================================
async function pageDetailCompte({ id }) {
  const [compte, operations, frais, clients] = await Promise.all([
    api.compte(id), api.operations({ compte_id: id }), api.frais(id), api.clients()]);
  definirTitre(`Compte ${compte.numero}`, `${compte.type === 'EPARGNE' ? 'Compte épargne' : 'Compte courant'} de ${compte.titulaire}`);
  ecouterPage('donnees:modifiees', () => naviguer());
  const totaux = F.calculerTotaux(operations);           // reduce (fonctionnel)
  const estEpargne = compte.type === 'EPARGNE';

  const formAssociation = Formulaire({
    champs: [{ nom: 'client_id', label: 'Nouveau titulaire', type: 'select', requis: true,
      options: clients.map((c) => ({ valeur: c.id, libelle: c.nom_complet })) }],
    valeurs: { client_id: compte.client_id }, libelleBouton: 'Associer le compte',
    surSoumission: async ({ client_id }) => {
      const reponse = await api.associerCompte(compte.id, Number(client_id));
      bus.emit('client:enregistre', reponse);
    },
  });

  return h('div', {},
    h('div', { class: 'fil' }, h('a', { href: '#/comptes' }, 'Comptes'), '/', compte.numero),
    h('div', { class: 'grille grille-1-2' },
      h('div', { class: 'pile' },
        CarteBancaire(compte),
        Carte({ titre: 'Informations du compte', corps: h('div', { class: 'fiche-infos' },
          h('div', {}, h('span', {}, 'Titulaire'), h('strong', {}, lienClient(compte.client_id, compte.titulaire))),
          h('div', {}, h('span', {}, 'Type'), h('strong', {}, BadgeTypeCompte(compte.type))),
          h('div', {}, h('span', {}, 'Ouverture'), h('strong', {}, dateCourte(compte.date_creation))),
          estEpargne
            ? [h('div', {}, h('span', {}, 'Taux d\'intérêt'), h('strong', {}, `${compte.taux_interet} %`)),
              h('div', {}, h('span', {}, 'Plafond par retrait'), h('strong', {}, F.formaterMontant(compte.plafond_retrait))),
              h('div', {}, h('span', {}, 'Intérêts annuels estimés'), h('strong', { class: 'credit' }, F.formaterMontant(compte.interets_annuels_estimes)))]
            : h('div', {}, h('span', {}, 'Découvert autorisé'), h('strong', {}, F.formaterMontant(compte.decouvert_autorise))),
          h('div', {}, h('span', {}, 'Règle de retrait'), h('strong', { style: { fontWeight: 500 } }, compte.regles))) }),
        Carte({ titre: 'Associer à un client', description: 'Changer le titulaire du compte', corps: formAssociation })),
      h('div', { class: 'pile' },
        h('div', { class: 'grille grille-3' },
          CarteStat({ titre: 'Crédits', valeur: F.formaterCentimes(totaux.credits), icone: 'depot', variante: 'succes' }),
          CarteStat({ titre: 'Débits', valeur: F.formaterCentimes(totaux.debits), icone: 'retrait', variante: 'danger' }),
          CarteStat({ titre: 'Frais simulés', valeur: F.formaterMontant(frais.total), sous: `sur ${frais.nombre_mois} mois`, icone: 'calculatrice', variante: 'alerte' })),
        Carte({ titre: 'Évolution du solde', description: 'Solde après chaque opération', corps: Courbe({ points: F.evolutionSolde(operations), couleur: estEpargne ? '#059669' : '#1d4ed8' }) }),
        Carte({ titre: 'Frais bancaires simulés', description: 'Calcul par fonctions pures (backend/paradigmes/fonctionnel.py)',
          corps: h('div', { class: 'fiche-infos' },
            h('div', {}, h('span', {}, 'Tenue de compte'), h('strong', {}, F.formaterMontant(frais.tenue_de_compte))),
            h('div', {}, h('span', {}, 'Retraits (20 DA / retrait)'), h('strong', {}, F.formaterMontant(frais.retraits))),
            h('div', {}, h('span', {}, 'Virements émis (0,5 %, min 50, max 500 DA)'), h('strong', {}, F.formaterMontant(frais.virements))),
            h('div', {}, h('span', {}, 'Total'), h('strong', {}, F.formaterMontant(frais.total)))) }),
        Carte({ titre: `Opérations (${operations.length})`, sansMarge: true,
          actions: [Bouton({ texte: 'Opérer', petit: true, variante: 'primaire', href: `#/operations?compte=${compte.id}` }),
            Bouton({ texte: 'Filtrer', petit: true, href: `#/historique?compte=${compte.id}` })],
          corps: Tableau({ colonnes: colonnesOperations(false), lignes: F.transformerPourAffichage(operations.slice(0, 12)), vide: 'Aucune opération.' }) }))));
}

// =====================================================================
// PAGE — Nouvelle opération (dépôt / retrait / virement)
// =====================================================================
const TYPES_OPERATION = {
  depot: { titre: 'Dépôt', bouton: 'Déposer', icone: 'depot', variante: 'succes', aide: 'Créditer un compte' },
  retrait: { titre: 'Retrait', bouton: 'Retirer', icone: 'retrait', variante: 'danger', aide: 'Débiter un compte' },
  virement: { titre: 'Virement', bouton: 'Effectuer le virement', icone: 'virement', variante: 'primaire', aide: 'Entre deux comptes' },
};

async function pageOperations({ params }) {
  let comptes = await api.comptes();
  let type = TYPES_OPERATION[params.get('type')] ? params.get('type') : 'depot';
  let soldeActuel = null;   // { solde, montant_disponible, regles } du compte sélectionné

  // --- éléments du formulaire
  const selectSource = h('select', { id: 'op-compte', required: true });
  const selectDestination = h('select', { id: 'op-destination' });
  const champMontant = h('input', { id: 'op-montant', inputmode: 'decimal', placeholder: '0,00', autocomplete: 'off' });
  const champLibelle = h('input', { id: 'op-libelle', placeholder: 'Facultatif (ex. : Versement salaire)', maxlength: 80 });
  const aideMontant = h('small', { class: 'aide' }, 'Montant strictement positif, 2 décimales maximum.');
  const valeurSolde = h('strong', {}, '—'), valeurDispo = h('strong', {}, '—'), valeurFutur = h('strong', {}, '—');
  const regles = h('small', { class: 'aide' });
  const bouton = h('button', { class: 'bouton bouton-large', type: 'submit', id: 'bouton-valider' });
  const champDestination = h('div', { class: 'champ' }, h('label', { for: 'op-destination' }, 'Compte destinataire ', h('span', { class: 'requis' }, '*')), selectDestination);
  const zoneResultat = h('div', { class: 'pile' }, Message('info', 'Le résultat de l\'opération s\'affichera ici.'));
  const journal = h('div', {});
  const journalSession = [];

  const remplirComptes = () => {
    const valeurSource = selectSource.value || params.get('compte') || '';
    const valeurDest = selectDestination.value;
    selectSource.replaceChildren(...optionsComptes(comptes).map((o) => h('option', { value: o.valeur }, o.libelle)));
    selectSource.value = valeurSource;
    selectDestination.replaceChildren(...optionsComptes(comptes.filter((c) => String(c.id) !== selectSource.value), 'Sélectionnez le compte destinataire')
      .map((o) => h('option', { value: o.valeur }, o.libelle)));
    selectDestination.value = comptes.some((c) => String(c.id) === valeurDest && valeurDest !== selectSource.value) ? valeurDest : '';
  };

  // Mise à jour de l'aperçu (solde actuel / disponible / solde après opération)
  const majApercu = () => {
    const verif = F.validerMontant(champMontant.value);       // fonction pure
    champMontant.classList.toggle('invalide', Boolean(champMontant.value) && !verif.valide);
    aideMontant.className = 'aide' + (champMontant.value ? (verif.valide ? ' ok' : ' erreur') : '');
    aideMontant.textContent = champMontant.value ? (verif.valide ? `Montant saisi : ${F.formaterCentimes(verif.centimes)}` : verif.message) : 'Montant strictement positif, 2 décimales maximum.';
    if (!soldeActuel) { valeurFutur.textContent = '—'; return; }
    const solde = F.versCentimes(soldeActuel.solde);
    const futur = F.previsualiserOperation(solde, verif.valide ? verif.centimes : 0, type);
    valeurFutur.textContent = F.formaterCentimes(futur);
    const depasse = type !== 'depot' && verif.valide && verif.centimes > F.versCentimes(soldeActuel.montant_disponible);
    valeurFutur.style.color = depasse ? 'var(--danger)' : '';
    if (depasse) { aideMontant.className = 'aide erreur'; aideMontant.textContent = 'Attention : le montant dépasse le disponible, l\'opération sera refusée.'; }
  };

  const chargerSolde = async () => {
    soldeActuel = null;
    [valeurSolde, valeurDispo].forEach((el) => { el.textContent = '—'; });
    regles.textContent = '';
    if (selectSource.value) {
      soldeActuel = await api.solde(selectSource.value);
      valeurSolde.textContent = F.formaterMontant(soldeActuel.solde);
      valeurDispo.textContent = F.formaterMontant(soldeActuel.montant_disponible);
      regles.textContent = soldeActuel.regles;
    }
    majApercu();
  };

  const appliquerType = () => {
    const t = TYPES_OPERATION[type];
    onglets.querySelectorAll('button').forEach((b) => b.classList.toggle('actif', b.dataset.type === type));
    champDestination.hidden = type !== 'virement';
    bouton.className = `bouton bouton-large bouton-${t.variante}`;
    bouton.replaceChildren(Icone(t.icone), t.bouton);
    libelleSource.firstChild.textContent = type === 'virement' ? 'Compte à débiter ' : 'Compte ';
    majApercu();
  };

  // --- ÉVÉNEMENTS « click » sur les onglets
  const onglets = h('div', { class: 'onglets-operation' }, Object.entries(TYPES_OPERATION).map(([cle, t]) =>
    h('button', { type: 'button', class: 'onglet-operation', dataset: { type: cle }, onClick: () => { type = cle; appliquerType(); } },
      h('span', { class: `stat-icone` }, Icone(t.icone)), h('span', {}, h('strong', {}, t.titre), h('small', {}, t.aide)))));
  const libelleSource = h('label', { for: 'op-compte' }, 'Compte ', h('span', { class: 'requis' }, '*'));

  // --- ÉVÉNEMENTS « change » et « input »
  selectSource.addEventListener('change', () => { remplirComptes(); chargerSolde().catch((e) => bus.emit('notification', { type: 'erreur', message: e.message })); });
  champMontant.addEventListener('input', majApercu);

  // --- ÉVÉNEMENT « submit » : envoi de l'opération
  const formulaire = h('form', { class: 'formulaire', novalidate: true, onSubmit: async (e) => {
    e.preventDefault();
    const verif = F.validerMontant(champMontant.value);
    if (!selectSource.value) return bus.emit('operation:refusee', { type, message: 'Veuillez sélectionner un compte.' });
    if (type === 'virement' && !selectDestination.value) return bus.emit('operation:refusee', { type, message: 'Veuillez sélectionner le compte destinataire.' });
    if (!verif.valide) return bus.emit('operation:refusee', { type, message: verif.message });
    const montant = (verif.centimes / 100).toFixed(2);
    bouton.disabled = true; bouton.classList.add('charge');
    try {
      const corps = { compte_id: Number(selectSource.value), montant, libelle: champLibelle.value || null };
      const reponse = type === 'depot' ? await api.deposer(corps)
        : type === 'retrait' ? await api.retirer(corps)
          : await api.virer({ compte_source_id: corps.compte_id, compte_destination_id: Number(selectDestination.value), montant, libelle: corps.libelle });
      bus.emit('operation:reussie', { type, reponse });
    } catch (erreur) {
      bus.emit('operation:refusee', { type, message: erreur.message });
    } finally {
      bouton.disabled = false; bouton.classList.remove('charge');
    }
  } },
  h('div', { class: 'champ' }, libelleSource, selectSource, regles),
  champDestination,
  h('div', { class: 'apercu-solde' },
    h('div', {}, h('small', {}, 'Solde actuel'), valeurSolde),
    h('div', {}, h('small', {}, 'Disponible au retrait'), valeurDispo),
    h('div', { class: 'futur' }, h('small', {}, 'Solde après opération'), valeurFutur)),
  h('div', { class: 'champ' }, h('label', { for: 'op-montant' }, 'Montant ', h('span', { class: 'requis' }, '*')),
    h('div', { class: 'champ-montant' }, champMontant, h('span', {}, 'DA')), aideMontant),
  h('div', { class: 'champ' }, h('label', { for: 'op-libelle' }, 'Libellé'), champLibelle),
  bouton);

  const ajouterJournal = (statut, texte) => {
    journalSession.unshift({ statut, texte, heure: new Date().toLocaleTimeString('fr-FR') });
    journal.replaceChildren(...journalSession.slice(0, 6).map((j) => h('div', { class: 'ligne', style: { padding: '8px 0', borderBottom: '1px dashed var(--bordure)', flexWrap: 'nowrap', alignItems: 'flex-start' } },
      Badge(j.statut === 'succes' ? 'Acceptée' : 'Refusée', j.statut === 'succes' ? 'succes' : 'danger'), h('small', { style: { flex: 1 } }, j.texte), h('small', { class: 'attenue' }, j.heure))));
  };

  // --- Abonnés aux événements applicatifs (réactions de la page)
  ecouterPage('operation:reussie', async ({ reponse }) => {
    zoneResultat.replaceChildren(Message('succes', reponse.message),
      h('div', { class: 'apercu-solde', style: { gridTemplateColumns: '1fr 1fr' } },
        h('div', {}, h('small', {}, 'Référence opération'), h('strong', { class: 'mono' }, reponse.operation?.id ? `#${reponse.operation.id}` : reponse.debit.reference)),
        h('div', { class: 'futur' }, h('small', {}, 'Nouveau solde'), h('strong', {}, F.formaterMontant(reponse.nouveau_solde)))));
    ajouterJournal('succes', reponse.message);
    champMontant.value = ''; champLibelle.value = '';
    comptes = await api.comptes();          // actualise les soldes affichés
    remplirComptes();
    await chargerSolde();
  });
  ecouterPage('operation:refusee', ({ message }) => {
    zoneResultat.replaceChildren(Message('erreur', message));
    ajouterJournal('erreur', message);
  });

  remplirComptes();
  appliquerType();
  if (selectSource.value) chargerSolde();

  return h('div', { class: 'grille grille-2-1' },
    Carte({ titre: 'Nouvelle opération', description: 'Chaque opération validée est enregistrée dans l\'historique', corps: h('div', { class: 'pile' }, onglets, formulaire) }),
    h('div', { class: 'pile' },
      Carte({ titre: 'Résultat', corps: zoneResultat }),
      Carte({ titre: 'Journal de la session', description: 'Opérations acceptées et refusées', corps: h('div', {}, journal, h('small', { class: 'attenue' }, 'Les opérations refusées ne sont pas enregistrées en base.')) }),
      Simulateur()));
}

/** Simulateur pédagogique de la Partie A (style impératif, exemple de l'énoncé). */
function Simulateur() {
  const solde = h('input', { value: '50000', inputmode: 'decimal' });
  const montant = h('input', { value: '12000', inputmode: 'decimal' });
  const decouvert = h('input', { value: '0', inputmode: 'decimal' });
  const sortie = h('pre', { class: 'trace' }, 'Cliquez sur « Simuler » pour exécuter l\'algorithme pas à pas.');
  const simuler = async () => {
    try {
      const r = await api.simulerRetrait({ solde: solde.value, montant: montant.value, decouvert_autorise: decouvert.value });
      sortie.replaceChildren(...r.etapes.map((e) => `${e}\n`), h('span', { class: r.accepte ? 'ok' : 'ko' },
        `=> ${r.accepte ? 'ACCEPTÉ' : 'REFUSÉ'} — nouveau solde : ${F.formaterMontant(r.nouveau_solde)}`));
    } catch (e) { sortie.textContent = e.message; }
  };
  return Carte({ titre: 'Simulateur de retrait', description: 'Partie A — algorithme impératif (exemple de l\'énoncé)',
    corps: h('div', { class: 'pile', style: { gap: '12px' } },
      h('div', { class: 'grille grille-3', style: { gap: '8px' } },
        h('div', { class: 'champ' }, h('label', {}, 'Solde'), solde),
        h('div', { class: 'champ' }, h('label', {}, 'Retrait'), montant),
        h('div', { class: 'champ' }, h('label', {}, 'Découvert'), decouvert)),
      Bouton({ texte: 'Simuler', icone: 'calculatrice', onClick: simuler }), sortie) });
}

// =====================================================================
// PAGE — Historique
// =====================================================================
async function pageHistorique({ params }) {
  const comptes = await api.comptes();
  const clientId = params.get('client');
  const filtres = {
    compte: h('select', { id: 'f-compte' }, optionsComptes(comptes, 'Tous les comptes').map((o) => h('option', { value: o.valeur }, o.libelle))),
    type: h('select', { id: 'f-type' }, [['', 'Tous les types'], ...Object.entries(F.LIBELLES_TYPES)].map(([v, l]) => h('option', { value: v }, l))),
    debut: h('input', { id: 'f-debut', type: 'date' }),
    fin: h('input', { id: 'f-fin', type: 'date' }),
    texte: h('input', { id: 'f-texte', type: 'search', placeholder: 'Libellé, compte, référence…' }),
  };
  filtres.compte.value = params.get('compte') ?? '';
  let operations = [];
  const zoneTotaux = h('div', { class: 'grille grille-4' });
  const zoneTableau = h('div', {}, Squelette(1));
  const titreTableau = h('h3', {}, 'Opérations');
  const infoClient = clientId ? h('div', {}, Message('info', h('span', {}, 'Filtre actif : opérations du client n° ', clientId, ' — ', h('a', { href: '#/historique' }, 'retirer le filtre')))) : null;

  // Pipeline fonctionnel : recherche texte -> transformation pour l'affichage
  const afficher = () => {
    const visibles = F.pipe((ops) => F.rechercherTexte(ops, filtres.texte.value), F.transformerPourAffichage)(operations);
    const t = F.calculerTotaux(visibles);                   // reduce
    zoneTotaux.replaceChildren(
      CarteStat({ titre: 'Total des dépôts', valeur: F.formaterCentimes(t.DEPOT), icone: 'depot', variante: 'succes' }),
      CarteStat({ titre: 'Total des retraits', valeur: F.formaterCentimes(t.RETRAIT), icone: 'retrait', variante: 'danger' }),
      CarteStat({ titre: 'Virements reçus / émis', valeur: F.formaterCentimes(t.VIREMENT_RECU), sous: `émis : ${F.formaterCentimes(t.VIREMENT_EMIS)}`, icone: 'virement', variante: 'violet' }),
      CarteStat({ titre: 'Flux net', valeur: F.formaterCentimes(t.net), sous: `${t.nombre} opération(s)`, icone: 'activite', variante: t.net < 0 ? 'danger' : '' }));
    titreTableau.textContent = `Opérations (${visibles.length})`;
    zoneTableau.replaceChildren(Tableau({ colonnes: colonnesOperations(), lignes: visibles, vide: 'Aucune opération ne correspond aux filtres.' }));
  };

  // Requête au serveur (filtrage SQL déclaratif : compte, type, période)
  const charger = async () => {
    try {
      operations = await api.operations({ compte_id: filtres.compte.value, client_id: clientId, type: filtres.type.value,
        date_debut: filtres.debut.value, date_fin: filtres.fin.value });
      afficher();
    } catch (e) { bus.emit('notification', { type: 'erreur', message: e.message }); }
  };

  [filtres.compte, filtres.type, filtres.debut, filtres.fin].forEach((el) => el.addEventListener('change', charger));
  filtres.texte.addEventListener('input', anti_rebond(afficher, 150));   // filtrage local (fonctionnel)
  ecouterPage('donnees:modifiees', charger);

  const reinitialiser = () => {
    filtres.compte.value = ''; filtres.type.value = ''; filtres.debut.value = ''; filtres.fin.value = ''; filtres.texte.value = '';
    charger();
  };
  const exporter = () => {
    const csv = F.versCSV(F.rechercherTexte(operations, filtres.texte.value));
    const lien = h('a', { href: URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' })), download: 'historique-bankservices.csv' });
    lien.click();
    bus.emit('notification', { type: 'info', message: 'Export CSV généré.' });
  };

  await charger();
  const champ = (libelle, el) => h('div', { class: 'champ' }, h('label', { for: el.id }, libelle), el);
  return h('div', { class: 'pile' },
    infoClient,
    Carte({ titre: 'Filtres', description: 'Compte, type et période : requête SQL côté serveur — recherche texte : filter() côté client',
      actions: [Bouton({ texte: 'Réinitialiser', petit: true, onClick: reinitialiser }), Bouton({ texte: 'Exporter CSV', icone: 'telecharger', petit: true, onClick: exporter })],
      corps: h('div', { class: 'filtres' }, champ('Compte', filtres.compte), champ('Type d\'opération', filtres.type),
        champ('Du', filtres.debut), champ('Au', filtres.fin), champ('Recherche', filtres.texte)) }),
    zoneTotaux,
    h('section', { class: 'carte' }, h('header', { class: 'carte-entete' }, titreTableau), zoneTableau));
}

// =====================================================================
// PAGE — Statistiques
// =====================================================================
async function pageStatistiques({ params }) {
  const comptes = await api.comptes();
  const selecteur = h('select', { 'aria-label': 'Compte analysé', style: { minWidth: '320px' } },
    optionsComptes(comptes, 'Toute la banque (tous les comptes)').map((o) => h('option', { value: o.valeur }, o.libelle)));
  selecteur.value = params.get('compte') ?? '';
  const zone = h('div', { class: 'pile' }, Squelette(3));

  const charger = async () => {
    const stats = await api.statistiques({ compte_id: selecteur.value });
    const t = stats.totaux;
    const mois = stats.par_mois;
    const couleursTypes = { DEPOT: COULEURS.depot, RETRAIT: COULEURS.retrait, VIREMENT_RECU: COULEURS.recu, VIREMENT_EMIS: COULEURS.emis };
    const totalOps = stats.par_type.reduce((acc, p) => acc + p.nombre, 0);
    zone.replaceChildren(
      h('div', { class: 'grille grille-4' },
        CarteStat({ titre: 'Total des dépôts', valeur: F.formaterMontant(t.total_depots), icone: 'depot', variante: 'succes' }),
        CarteStat({ titre: 'Total des retraits', valeur: F.formaterMontant(t.total_retraits), icone: 'retrait', variante: 'danger' }),
        CarteStat({ titre: 'Flux net', valeur: F.formaterMontant(t.flux_net), sous: 'crédits − débits', icone: 'activite', variante: 'violet' }),
        CarteStat({ titre: 'Opérations', valeur: t.nombre_operations, sous: `moyenne ${F.formaterMontant(t.montant_moyen)}`, icone: 'historique', variante: 'alerte' })),
      h('div', { class: 'grille grille-2-1' },
        Carte({ titre: 'Évolution mensuelle', description: 'Montants par mois et par type d\'opération',
          corps: Histogramme({ categories: mois.map((m) => m.mois), series: [
            { nom: 'Dépôts', couleur: COULEURS.depot, valeurs: mois.map((m) => F.versCentimes(m.depots)) },
            { nom: 'Retraits', couleur: COULEURS.retrait, valeurs: mois.map((m) => F.versCentimes(m.retraits)) },
            { nom: 'Virements reçus', couleur: COULEURS.recu, valeurs: mois.map((m) => F.versCentimes(m.virements_recus)) },
            { nom: 'Virements émis', couleur: COULEURS.emis, valeurs: mois.map((m) => F.versCentimes(m.virements_emis)) },
          ] }) }),
        Carte({ titre: 'Répartition par type', description: 'Part de chaque type dans les montants',
          corps: Anneau({ centre: String(totalOps), sousCentre: 'opérations',
            segments: stats.par_type.map((p) => ({ libelle: p.libelle, valeur: F.versCentimes(p.total), couleur: couleursTypes[p.type], texte: F.formaterMontant(p.total) })) }) })),
      h('div', { class: 'grille grille-2' },
        Carte({ titre: 'Tableau mensuel', description: 'Vue SQL v_stats_mensuelles (GROUP BY)', sansMarge: true,
          corps: Tableau({ lignes: [...mois].reverse(), colonnes: [
            { titre: 'Mois', rendu: (m) => h('strong', {}, libelleMois(m.mois)) },
            { titre: 'Dépôts', classe: 'droite', rendu: (m) => h('span', { class: 'montant credit' }, F.formaterMontant(m.depots)) },
            { titre: 'Retraits', classe: 'droite', rendu: (m) => h('span', { class: 'montant debit' }, F.formaterMontant(m.retraits)) },
            { titre: 'Virements émis', classe: 'droite', rendu: (m) => h('span', { class: 'montant' }, F.formaterMontant(m.virements_emis)) },
            { titre: 'Nb', classe: 'centre', rendu: (m) => m.nombre },
          ] }) }),
        h('div', { class: 'pile' },
          Carte({ titre: 'Totaux par type', description: 'Agrégation SQL : COUNT() et SUM()', sansMarge: true,
            corps: Tableau({ lignes: stats.par_type, colonnes: [
              { titre: 'Type', rendu: (p) => BadgeTypeOperation(p.type, p.libelle) },
              { titre: 'Nombre', classe: 'centre', cle: 'nombre' },
              { titre: 'Montant total', classe: 'droite', rendu: (p) => h('span', { class: 'montant' }, F.formaterMontant(p.total)) },
            ] }) }),
          stats.frais_simules
            ? Carte({ titre: 'Frais simulés et indicateurs', description: 'Fonctions pures (reduce)', corps: h('div', { class: 'fiche-infos' },
              h('div', {}, h('span', {}, 'Frais de tenue de compte'), h('strong', {}, F.formaterMontant(stats.frais_simules.tenue_de_compte))),
              h('div', {}, h('span', {}, 'Frais sur retraits'), h('strong', {}, F.formaterMontant(stats.frais_simules.retraits))),
              h('div', {}, h('span', {}, 'Frais sur virements'), h('strong', {}, F.formaterMontant(stats.frais_simules.virements))),
              h('div', {}, h('span', {}, 'Total des frais'), h('strong', {}, F.formaterMontant(stats.frais_simules.total))),
              h('div', {}, h('span', {}, 'Plus grosse opération'), h('strong', {}, F.formaterMontant(t.plus_grosse_operation)))) })
            : Carte({ titre: 'Répartition des comptes', sansMarge: true, corps: Tableau({ lignes: stats.repartition_comptes, colonnes: [
              { titre: 'Type', rendu: (r) => BadgeTypeCompte(r.type) },
              { titre: 'Nombre', classe: 'centre', cle: 'nombre' },
              { titre: 'Encours', classe: 'droite', rendu: (r) => h('span', { class: 'montant' }, F.formaterMontant(r.encours)) },
            ] }) }))));
  };
  selecteur.addEventListener('change', () => charger().catch((e) => bus.emit('notification', { type: 'erreur', message: e.message })));
  ecouterPage('donnees:modifiees', charger);
  await charger();
  return h('div', { class: 'pile' },
    h('div', { class: 'ligne' }, h('strong', {}, 'Périmètre analysé :'), selecteur), zone);
}

// =====================================================================
// PAGE — Paradigmes (tableau du rapport, données déclarées)
// =====================================================================
const PARADIGMES = [
  { nom: 'Impératif', variante: 'primaire', fonctionnalite: 'Calcul du solde, validation d\'un retrait, acceptation/refus, totaux par boucle, simulateur pas à pas',
    fichier: 'backend/paradigmes/imperatif.py', elements: 'calculer_solde_imperatif(), traiter_retrait_imperatif(), calculer_totaux_imperatif()',
    justification: 'Les règles de calcul sont des séquences d\'étapes avec conditions et boucles : le contrôle explicite du flux les rend lisibles et vérifiables.' },
  { nom: 'Procédural', variante: 'succes', fonctionnalite: 'Fonctions métier réutilisables appelées par les classes et l\'API',
    fichier: 'backend/paradigmes/procedural.py', elements: 'calculerSolde(), verifierMontant(), effectuerDepot(), effectuerRetrait(), calculerTotalOperations()',
    justification: 'Chaque fonction a des paramètres et un résultat clairs : réutilisation (comptes, API, tests), testabilité et absence de duplication.' },
  { nom: 'Orienté objet', variante: 'violet', fonctionnalite: 'Modélisation : clients, comptes, transactions, banque ; règle de retrait propre à chaque type de compte',
    fichier: 'backend/poo/*.py', elements: 'Client, CompteBancaire (abstraite), CompteCourant, CompteEpargne, Transaction, Banque',
    justification: 'Entités du domaine avec état et comportement : encapsulation du solde, héritage et polymorphisme de regle_retrait().' },
  { nom: 'Fonctionnel', variante: 'alerte', fonctionnalite: 'Filtres, transformation pour l\'affichage, totaux, statistiques, frais simulés',
    fichier: 'backend/paradigmes/fonctionnel.py, frontend/js/fonctionnel.js', elements: 'filter(), map(), reduce(), composer()/pipe(), calculer_frais()',
    justification: 'Les statistiques sont des transformations de collections : fonctions pures sans effet de bord, faciles à tester et à combiner.' },
  { nom: 'Déclaratif', variante: 'danger', fonctionnalite: 'Schéma et contraintes SQL, requêtes d\'agrégation, vues, HTML/CSS, composants et formulaires décrits par configuration',
    fichier: 'backend/donnees/schema.sql, depot_sql.py, frontend/index.html, js/composants.js', elements: 'CHECK, VIEW, GROUP BY, SUM(), Tableau({colonnes}), Formulaire({champs})',
    justification: 'On décrit le résultat attendu (quelles données, quelle interface), le moteur SQL et le navigateur choisissent comment le produire.' },
  { nom: 'Événementiel', variante: '', fonctionnalite: 'Clic « Déposer », soumission des formulaires, messages, actualisation du solde, recherche et filtrage en direct',
    fichier: 'frontend/js/app.js, js/evenements.js', elements: 'addEventListener(click/submit/input/change/keydown/hashchange), BusEvenements',
    justification: 'Une interface Web attend les actions de l\'utilisateur : le code réagit aux événements au lieu de suivre un ordre fixe.' },
];

function pageParadigmes() {
  return h('div', { class: 'pile' },
    Message('info', 'Chaîne d\'appel d\'une opération : événement « submit » (événementiel) → API FastAPI (déclaratif) → Banque/CompteBancaire (POO) → effectuerRetrait() (procédural) → traiter_retrait_imperatif() (impératif) → INSERT/UPDATE SQL atomique (déclaratif) → statistiques par reduce() (fonctionnel).'),
    Carte({ titre: 'Paradigmes de programmation utilisés', description: 'Tableau demandé dans le rapport', sansMarge: true,
      corps: Tableau({ lignes: PARADIGMES, colonnes: [
        { titre: 'Paradigme', rendu: (p) => Badge(p.nom, p.variante) },
        { titre: 'Fonctionnalité réalisée', rendu: (p) => h('small', {}, p.fonctionnalite) },
        { titre: 'Fichier / classe / fonction', rendu: (p) => h('div', {}, h('code', { class: 'paradigme-code' }, p.fichier), h('div', { style: { marginTop: '4px' } }, h('small', { class: 'attenue' }, p.elements))) },
        { titre: 'Justification', rendu: (p) => h('small', {}, p.justification) },
      ] }) }));
}

// =====================================================================
// Routeur (événement « hashchange »)
// =====================================================================
const ROUTES = [
  { motif: /^tableau-de-bord$/, page: pageTableauDeBord, titre: 'Tableau de bord', sous: 'Vue d\'ensemble de l\'activité de la banque' },
  { motif: /^clients$/, page: pageClients, titre: 'Clients', sous: 'Ajouter, modifier, rechercher et consulter les clients' },
  { motif: /^clients\/(\d+)$/, page: pageFicheClient, titre: 'Fiche client', sous: '' },
  { motif: /^comptes$/, page: pageComptes, titre: 'Comptes bancaires', sous: 'Créer, associer et consulter les comptes' },
  { motif: /^comptes\/(\d+)$/, page: pageDetailCompte, titre: 'Compte', sous: '' },
  { motif: /^operations$/, page: pageOperations, titre: 'Nouvelle opération', sous: 'Dépôt, retrait et virement entre comptes' },
  { motif: /^historique$/, page: pageHistorique, titre: 'Historique des opérations', sous: 'Consulter et filtrer les opérations par type et par date' },
  { motif: /^statistiques$/, page: pageStatistiques, titre: 'Statistiques', sous: 'Totaux, tableaux et graphiques' },
  { motif: /^paradigmes$/, page: pageParadigmes, titre: 'Paradigmes utilisés', sous: 'Où et pourquoi chaque paradigme est utilisé dans BankServices' },
];

function definirTitre(titre, sous) {
  document.getElementById('titre-page').textContent = titre;
  document.getElementById('sous-titre-page').textContent = sous ?? '';
  document.title = `${titre} — BankServices`;
}

let jetonNavigation = 0;
async function naviguer() {
  const [chemin = '', requete = ''] = location.hash.replace(/^#\/?/, '').split('?');
  const route = ROUTES.find((r) => r.motif.test(chemin)) ?? ROUTES[0];
  const [, id] = chemin.match(route.motif) ?? [];
  abonnementsPage.forEach((desabonner) => desabonner());
  abonnementsPage = [];
  definirTitre(route.titre, route.sous);
  const section = chemin.split('/')[0] || 'tableau-de-bord';
  document.querySelectorAll('.menu a').forEach((a) => a.classList.toggle('actif', a.dataset.route === section));
  document.getElementById('sidebar').classList.remove('ouverte');
  const jeton = ++jetonNavigation;
  contenu.replaceChildren(Squelette(3));
  try {
    const vue = await route.page({ id, params: new URLSearchParams(requete) });
    if (jeton !== jetonNavigation) return;      // une autre navigation a eu lieu entre-temps
    contenu.replaceChildren(vue);
    contenu.style.animation = 'none'; void contenu.offsetWidth; contenu.style.animation = '';
  } catch (erreur) {
    if (jeton === jetonNavigation) contenu.replaceChildren(Message('erreur', erreur.message));
  }
}

// =====================================================================
// Démarrage : enregistrement des gestionnaires d'événements globaux
// =====================================================================
window.addEventListener('hashchange', naviguer);
document.getElementById('bouton-menu').addEventListener('click', () => document.getElementById('sidebar').classList.toggle('ouverte'));

async function verifierServeur() {
  const temoin = document.getElementById('etat-serveur');
  try { await api.sante(); temoin.className = 'etat-serveur ok'; temoin.textContent = 'API connectée'; }
  catch { temoin.className = 'etat-serveur ko'; temoin.textContent = 'API hors ligne'; }
}
setInterval(verifierServeur, 30000);     // événement temporel

hydraterIcones();
verifierServeur();
if (!location.hash) location.hash = '#/tableau-de-bord';
else naviguer();
