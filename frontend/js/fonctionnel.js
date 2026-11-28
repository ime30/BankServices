/**
 * PARTIE D — Programmation fonctionnelle (côté client)
 * ----------------------------------------------------
 * Fonctions PURES : aucune ne modifie ses arguments ni le DOM, aucune n'appelle
 * le serveur. Même entrée => même sortie. On utilise filter(), map(), reduce()
 * et la composition (pipe). Les montants sont manipulés en CENTIMES (entiers)
 * pour éviter les erreurs d'arrondi des nombres flottants (0.1 + 0.2 !== 0.3).
 */

export const LIBELLES_TYPES = Object.freeze({
  DEPOT: 'Dépôt',
  RETRAIT: 'Retrait',
  VIREMENT_EMIS: 'Virement émis',
  VIREMENT_RECU: 'Virement reçu',
});

const TYPES_CREDIT = Object.freeze(['DEPOT', 'VIREMENT_RECU']);

/** "12000.50" -> 1200050 (conversion exacte, sans passer par un flottant). */
export const versCentimes = (valeur) => {
  const texte = String(valeur ?? '0').trim().replace(/\s/g, '').replace(',', '.');
  const negatif = texte.startsWith('-');
  const [entier = '0', decimales = ''] = texte.replace(/^[-+]/, '').split('.');
  const centimes = Number(entier || '0') * 100 + Number((decimales + '00').slice(0, 2));
  return negatif ? -centimes : centimes;
};

/** 1200050 -> "12 000,50 DA" */
export const formaterCentimes = (centimes, avecDevise = true) => {
  const signe = centimes < 0 ? '-' : '';
  const absolu = Math.abs(centimes);
  const entier = String(Math.floor(absolu / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
  const dec = String(absolu % 100).padStart(2, '0');
  return `${signe}${entier},${dec}${avecDevise ? ' DA' : ''}`;
};

export const formaterMontant = (valeur, avecDevise = true) => formaterCentimes(versCentimes(valeur), avecDevise);

/** Version compacte pour les axes de graphiques : 1 250 000 DA -> "1,25 M" */
export const formaterCompact = (centimes) => {
  const da = centimes / 100;
  if (Math.abs(da) >= 1e6) return `${(da / 1e6).toFixed(2).replace('.', ',')} M`;
  if (Math.abs(da) >= 1e3) return `${Math.round(da / 1e3)} k`;
  return String(Math.round(da));
};

export const estCredit = (op) => TYPES_CREDIT.includes(op.type);

// ------------------------------------------------------------- composition
export const pipe = (...fonctions) => (valeur) => fonctions.reduce((acc, f) => f(acc), valeur);

// ------------------------------------------------------------------ filter
export const filtrerParType = (operations, type) =>
  type ? operations.filter((op) => op.type === type) : operations;

export const filtrerParPeriode = (operations, debut, fin) =>
  operations.filter((op) => {
    const jour = op.date.slice(0, 10);
    return (!debut || jour >= debut) && (!fin || jour <= fin);
  });

export const rechercherTexte = (operations, terme) => {
  const t = (terme || '').trim().toLowerCase();
  return t
    ? operations.filter((op) =>
        [op.libelle, op.numero_compte, op.titulaire, op.numero_compte_lie, op.reference]
          .filter(Boolean)
          .some((champ) => champ.toLowerCase().includes(t)))
    : operations;
};

// --------------------------------------------------------------------- map
export const versLigneAffichage = (op) => ({
  ...op,
  libelleType: LIBELLES_TYPES[op.type] ?? op.type,
  sens: estCredit(op) ? 'credit' : 'debit',
  montantSigne: (estCredit(op) ? '+' : '−') + formaterMontant(op.montant),
  jour: new Date(op.date.replace(' ', 'T')).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' }),
  heure: op.date.slice(11, 16),
});

export const transformerPourAffichage = (operations) => operations.map(versLigneAffichage);

// ------------------------------------------------------------------ reduce
export const sommeCentimes = (operations) =>
  operations.reduce((total, op) => total + versCentimes(op.montant), 0);

export const calculerTotaux = (operations) => {
  const parType = operations.reduce(
    (acc, op) => ({ ...acc, [op.type]: (acc[op.type] ?? 0) + versCentimes(op.montant) }),
    { DEPOT: 0, RETRAIT: 0, VIREMENT_EMIS: 0, VIREMENT_RECU: 0 },
  );
  const credits = parType.DEPOT + parType.VIREMENT_RECU;
  const debits = parType.RETRAIT + parType.VIREMENT_EMIS;
  return Object.freeze({ ...parType, credits, debits, net: credits - debits, nombre: operations.length });
};

export const grouperParMois = (operations) =>
  operations.reduce((acc, op) => {
    const mois = op.date.slice(0, 7);
    const courant = acc[mois] ?? { credits: 0, debits: 0 };
    const cle = estCredit(op) ? 'credits' : 'debits';
    return { ...acc, [mois]: { ...courant, [cle]: courant[cle] + versCentimes(op.montant) } };
  }, {});

export const trierPar = (cle, sens = 'desc') => (liste) =>
  [...liste].sort((a, b) => (a[cle] < b[cle] ? -1 : a[cle] > b[cle] ? 1 : 0) * (sens === 'desc' ? -1 : 1));

/** Évolution du solde d'un compte : points (date, solde) triés chronologiquement. */
export const evolutionSolde = (operations) =>
  trierPar('date', 'asc')(operations).map((op) => ({ x: op.date.slice(0, 10), y: versCentimes(op.solde_apres) }));

/** Prévisualisation pure d'une opération (aucun effet) : nouveau solde estimé. */
export const previsualiserOperation = (soldeCentimes, montantCentimes, type) =>
  type === 'depot' ? soldeCentimes + montantCentimes : soldeCentimes - montantCentimes;

/** Validation pure d'un montant saisi : { valide, message, centimes }. */
export const validerMontant = (saisie) => {
  const texte = String(saisie ?? '').trim().replace(/\s/g, '').replace(',', '.');
  if (!texte) return { valide: false, message: 'Saisissez un montant.', centimes: 0 };
  if (!/^\d+(\.\d{1,2})?$/.test(texte)) return { valide: false, message: 'Montant invalide (2 décimales maximum).', centimes: 0 };
  const centimes = versCentimes(texte);
  if (centimes <= 0) return { valide: false, message: 'Le montant doit être strictement positif.', centimes: 0 };
  return { valide: true, message: '', centimes };
};

/** Export CSV (pur : retourne une chaîne). */
export const versCSV = (operations) => {
  const entetes = ['Date', 'Compte', 'Titulaire', 'Type', 'Libellé', 'Montant', 'Solde après', 'Référence'];
  const echapper = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
  const lignes = operations.map((op) =>
    [op.date, op.numero_compte, op.titulaire, LIBELLES_TYPES[op.type], op.libelle,
      (estCredit(op) ? '' : '-') + op.montant, op.solde_apres, op.reference].map(echapper).join(';'));
  return [entetes.map(echapper).join(';'), ...lignes].join('\n');
};

export const initiales = (nom) =>
  nom.split(/\s+/).filter(Boolean).slice(0, 2).map((m) => m[0].toUpperCase()).join('');

const COULEURS_AVATAR = ['#2563eb', '#7c3aed', '#db2777', '#ea580c', '#0d9488', '#4f46e5', '#0891b2', '#65a30d'];
export const couleurAvatar = (texte) =>
  COULEURS_AVATAR[[...String(texte)].reduce((acc, c) => acc + c.charCodeAt(0), 0) % COULEURS_AVATAR.length];
