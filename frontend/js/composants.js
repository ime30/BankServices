/**
 * PARTIE E — Composants d'interface déclaratifs
 * ---------------------------------------------
 * Une page DÉCRIT ce qu'elle veut afficher (des colonnes, des champs, des
 * cartes) sous forme de données de configuration ; les composants ci-dessous
 * se chargent de produire le DOM. Aucune page ne manipule le DOM pas à pas.
 *
 *   Tableau({ colonnes: [{ titre: 'Client', cle: 'nom' }], lignes })
 *   Formulaire({ champs: [{ nom: 'email', type: 'email', requis: true }] })
 */
import { couleurAvatar, initiales } from './fonctionnel.js';

// ------------------------------------------------------------- hyperscript
export function h(balise, props = {}, ...enfants) {
  const el = document.createElementNS(
    props.svg ? 'http://www.w3.org/2000/svg' : 'http://www.w3.org/1999/xhtml', balise);
  for (const [cle, valeur] of Object.entries(props || {})) {
    if (valeur === undefined || valeur === null || valeur === false || cle === 'svg') continue;
    if (cle.startsWith('on') && typeof valeur === 'function') el.addEventListener(cle.slice(2).toLowerCase(), valeur);
    else if (cle === 'class') el.setAttribute('class', Array.isArray(valeur) ? valeur.filter(Boolean).join(' ') : valeur);
    else if (cle === 'style' && typeof valeur === 'object') Object.assign(el.style, valeur);
    else if (cle === 'dataset') Object.assign(el.dataset, valeur);
    else if (cle === 'html') el.innerHTML = valeur;
    else if (cle in el && !props.svg && typeof valeur !== 'string') el[cle] = valeur;
    else el.setAttribute(cle, valeur === true ? '' : valeur);
  }
  ajouterEnfants(el, enfants);
  return el;
}

function ajouterEnfants(el, enfants) {
  for (const enfant of enfants.flat(Infinity)) {
    if (enfant === null || enfant === undefined || enfant === false) continue;
    el.append(enfant instanceof Node ? enfant : document.createTextNode(String(enfant)));
  }
}

// ------------------------------------------------------------------ icônes
const CHEMINS = {
  tableau: 'M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z',
  graphique: 'M4 20h16M7 16V10m5 6V5m5 11v-4',
  clients: 'M16 19v-1a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v1m14-8a3 3 0 1 0 0-6m6 14v-1a4 4 0 0 0-3-3.9M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
  carte: 'M3 7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zm0 3h18M7 15h4',
  echange: 'M7 4 3 8l4 4M3 8h14m0 12 4-4-4-4m4 4H7',
  historique: 'M3 12a9 9 0 1 0 3-6.7L3 8m0-5v5h5m4-1v5l3 2',
  code: 'm8 9-4 3 4 3m8-6 4 3-4 3m-3-9-2 12',
  plus: 'M12 5v14M5 12h14',
  recherche: 'm21 21-4.3-4.3M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14z',
  depot: 'M12 4v12m0 0-5-5m5 5 5-5M5 20h14',
  retrait: 'M12 20V8m0 0-5 5m5-5 5 5M5 4h14',
  virement: 'M4 9h14l-4-4m6 10H6l4 4',
  succes: 'M22 11.1V12a10 10 0 1 1-5.9-9.1M22 4 12 14l-3-3',
  erreur: 'M12 8v4m0 4h.01M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z',
  info: 'M12 16v-4m0-4h.01M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z',
  portefeuille: 'M20 12V8H6a2 2 0 0 1 0-4h12v4M4 6v12a2 2 0 0 0 2 2h14v-4m-2-4a2 2 0 0 0 0 4h4v-4z',
  activite: 'M22 12h-4l-3 9L9 3l-3 9H2',
  telecharger: 'M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4m4-5 5 5 5-5m-5 5V3',
  modifier: 'M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z',
  oeil: 'M1 12s4-8 11-8 11 8 11 8-4 8-11 8S1 12 1 12zm11 3a3 3 0 1 0 0-6 3 3 0 0 0 0 6z',
  calculatrice: 'M6 2h12a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm2 4h8v4H8zm0 8h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01M16 18h.01',
  lien: 'M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7',
};

export const Icone = (nom) => h('svg', { svg: true, viewBox: '0 0 24 24', fill: 'none', stroke: 'currentColor',
  'stroke-width': '2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round', 'aria-hidden': 'true' },
  h('path', { svg: true, d: CHEMINS[nom] ?? CHEMINS.info }));

/** Remplace chaque <span data-icone="x"> du document par l'icône correspondante. */
export const hydraterIcones = (racine = document) =>
  racine.querySelectorAll('[data-icone]:empty').forEach((el) => el.append(Icone(el.dataset.icone)));

// --------------------------------------------------------------- éléments
export const Badge = (texte, variante = '') => h('span', { class: ['badge', variante && `badge-${variante}`] }, texte);

export const BadgeTypeCompte = (type) =>
  type === 'EPARGNE' ? Badge('Épargne', 'succes') : Badge('Courant', 'primaire');

export const BadgeTypeOperation = (type, libelle) => {
  const variantes = { DEPOT: 'succes', RETRAIT: 'danger', VIREMENT_EMIS: 'alerte', VIREMENT_RECU: 'violet' };
  return Badge(libelle, variantes[type]);
};

export const Avatar = (nom, taille) =>
  h('span', { class: 'avatar', style: { background: couleurAvatar(nom), ...(taille ? { width: taille, height: taille } : {}) } }, initiales(nom));

export const Identite = (nom, sousTitre) =>
  h('div', { class: 'identite' }, Avatar(nom), h('div', {}, h('strong', {}, nom), sousTitre && h('small', {}, sousTitre)));

export const Bouton = ({ texte, icone, variante, petit, onClick, type = 'button', href, ...reste }) => {
  const classes = ['bouton', variante && `bouton-${variante}`, petit && 'bouton-petit'];
  const contenu = [icone && h('span', { class: 'icone' }, Icone(icone)), texte];
  return href
    ? h('a', { class: classes, href, ...reste }, ...contenu)
    : h('button', { class: classes, type, onClick, ...reste }, ...contenu);
};

export const Carte = ({ titre, description, actions, corps, sansMarge, classe }) =>
  h('section', { class: ['carte', classe] },
    titre && h('header', { class: 'carte-entete' },
      h('div', {}, h('h3', {}, titre), description && h('p', {}, description)),
      actions && h('div', { class: 'ligne' }, actions)),
    h('div', { class: ['carte-corps', sansMarge && 'sans-marge'] }, corps));

export const CarteStat = ({ titre, valeur, sous, icone, variante }) =>
  h('div', { class: ['carte', 'stat', variante] },
    h('div', { class: 'stat-icone' }, Icone(icone)),
    h('div', { style: { minWidth: 0 } },
      h('div', { class: 'stat-titre' }, titre),
      h('div', { class: 'stat-valeur' }, valeur),
      sous && h('div', { class: 'stat-sous' }, sous)));

export const Message = (type, texte) =>
  h('div', { class: ['message', type], role: 'status' }, Icone(type === 'erreur' ? 'erreur' : type === 'succes' ? 'succes' : 'info'), h('div', {}, texte));

export const Squelette = (n = 3) => h('div', { class: 'chargement' }, Array.from({ length: n }, () => h('div', { class: 'squelette' })));

// ---------------------------------------------------------------- tableau
/**
 * colonnes : [{ titre, cle, rendu?(ligne), classe? }]
 * La page décrit les colonnes ; le composant génère l'en-tête et les lignes.
 */
export function Tableau({ colonnes, lignes, vide = 'Aucune donnée à afficher.', surClicLigne }) {
  if (!lignes.length) return h('div', { class: 'vide' }, vide);
  return h('div', { class: 'tableau-conteneur' },
    h('table', {},
      h('thead', {}, h('tr', {}, colonnes.map((c) => h('th', { class: c.classe }, c.titre)))),
      h('tbody', {}, lignes.map((ligne) =>
        h('tr', { class: surClicLigne && 'cliquable', onClick: surClicLigne && ((e) => { if (!e.target.closest('a,button')) surClicLigne(ligne); }) },
          colonnes.map((c) => h('td', { class: c.classe }, c.rendu ? c.rendu(ligne) : ligne[c.cle])))))));
}

// ------------------------------------------------------------- formulaire
/**
 * champs : [{ nom, label, type, requis, options, aide, placeholder, colonne, visibleSi(valeurs) }]
 * surSoumission(donnees, formulaire) est appelé à l'événement « submit ».
 */
export function Formulaire({ champs, valeurs = {}, libelleBouton = 'Enregistrer', surSoumission, surChangement }) {
  const zoneMessage = h('div');
  const bouton = h('button', { class: 'bouton bouton-primaire bouton-large', type: 'submit' }, libelleBouton);

  const champ = (def) => {
    const id = `champ-${def.nom}`;
    const commun = { id, name: def.nom, required: def.requis, placeholder: def.placeholder ?? '' };
    let controle;
    if (def.type === 'select') {
      controle = h('select', commun, def.options.map((o) =>
        h('option', { value: o.valeur, selected: String(valeurs[def.nom] ?? '') === String(o.valeur) }, o.libelle)));
    } else if (def.type === 'textarea') {
      controle = h('textarea', { ...commun, rows: 2 }, valeurs[def.nom] ?? '');
    } else {
      controle = h('input', { ...commun, type: def.type ?? 'text', value: valeurs[def.nom] ?? '',
        step: def.step, min: def.min, max: def.max, inputmode: def.inputmode, autocomplete: 'off' });
    }
    return h('div', { class: 'champ', dataset: { champ: def.nom } },
      h('label', { for: id }, def.label, def.requis && h('span', { class: 'requis' }, ' *')),
      controle, def.aide && h('small', { class: 'aide' }, def.aide));
  };

  // regroupe deux champs « colonne » consécutifs sur une même ligne
  const blocs = [];
  for (let i = 0; i < champs.length; i++) {
    if (champs[i].colonne && champs[i + 1]?.colonne) { blocs.push(h('div', { class: 'grille grille-2' }, champ(champs[i]), champ(champs[i + 1]))); i++; }
    else blocs.push(champ(champs[i]));
  }

  const form = h('form', { class: 'formulaire', novalidate: true }, blocs, zoneMessage, bouton);
  const lire = () => Object.fromEntries(new FormData(form).entries());
  const appliquerVisibilite = () => {
    const v = lire();
    champs.filter((c) => c.visibleSi).forEach((c) => {
      form.querySelector(`[data-champ="${c.nom}"]`).hidden = !c.visibleSi(v);
    });
  };

  form.addEventListener('change', () => { appliquerVisibilite(); surChangement?.(lire(), form); });
  form.addEventListener('submit', async (evenement) => {
    evenement.preventDefault();
    zoneMessage.replaceChildren();
    const manquants = champs.filter((c) => c.requis && !(c.visibleSi && !c.visibleSi(lire())) && !String(lire()[c.nom] ?? '').trim());
    if (manquants.length) {
      zoneMessage.append(Message('erreur', `Champ(s) obligatoire(s) : ${manquants.map((c) => c.label).join(', ')}.`));
      return;
    }
    bouton.disabled = true; bouton.classList.add('charge');
    try {
      await surSoumission(lire(), form);
    } catch (erreur) {
      zoneMessage.append(Message('erreur', erreur.message));
    } finally {
      bouton.disabled = false; bouton.classList.remove('charge');
    }
  });
  queueMicrotask(appliquerVisibilite);
  return form;
}
