/**
 * Graphiques SVG sans bibliothèque externe (fonctionne hors connexion).
 * Chaque graphique est DÉCRIT par des données (séries, segments) puis rendu.
 */
import { h } from './composants.js';
import { formaterCentimes, formaterCompact } from './fonctionnel.js';

const s = (balise, props = {}, ...enfants) => h(balise, { svg: true, ...props }, ...enfants);
const NOMS_MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
export const libelleMois = (cle) => { const [a, m] = cle.split('-'); return `${NOMS_MOIS[Number(m) - 1]} ${a.slice(2)}`; };

const echelle = (max) => {
  if (max <= 0) return { max: 100, pas: 25 };
  const brut = max / 4;
  const puissance = 10 ** Math.floor(Math.log10(brut));
  const pas = [1, 2, 2.5, 5, 10].map((m) => m * puissance).find((p) => p >= brut);
  return { max: pas * 4, pas };
};

export const Legende = (series) =>
  h('div', { class: 'legende' }, series.map((serie) => h('span', {}, h('i', { style: { background: serie.couleur } }), serie.nom)));

/** Histogramme groupé : { categories: ['2026-06', ...], series: [{ nom, couleur, valeurs: [centimes...] }] } */
export function Histogramme({ categories, series, hauteur = 260 }) {
  const largeur = 720, marge = { haut: 12, droite: 8, bas: 28, gauche: 52 };
  const zoneL = largeur - marge.gauche - marge.droite, zoneH = hauteur - marge.haut - marge.bas;
  const maxi = Math.max(0, ...series.flatMap((serie) => serie.valeurs));
  const { max, pas } = echelle(maxi);
  const y = (v) => marge.haut + zoneH - (v / max) * zoneH;
  const groupe = zoneL / Math.max(categories.length, 1);
  const barre = Math.min(26, (groupe * 0.72) / series.length);

  const graduations = Array.from({ length: 5 }, (_, i) => i * pas).map((v) => s('g', {},
    s('line', { class: 'grille-ligne', x1: marge.gauche, x2: largeur - marge.droite, y1: y(v), y2: y(v) }),
    s('text', { x: marge.gauche - 8, y: y(v) + 4, 'text-anchor': 'end' }, formaterCompact(v))));

  const barres = categories.map((cat, i) => {
    const debut = marge.gauche + i * groupe + (groupe - barre * series.length) / 2;
    return s('g', {},
      series.map((serie, j) => {
        const v = serie.valeurs[i] ?? 0;
        return s('rect', { class: 'barre', x: debut + j * barre + 1, y: y(v), width: Math.max(barre - 2, 2),
          height: Math.max(zoneH + marge.haut - y(v), v > 0 ? 1 : 0), rx: 4, fill: serie.couleur },
          s('title', {}, `${serie.nom} — ${libelleMois(cat)} : ${formaterCentimes(v)}`));
      }),
      s('text', { x: marge.gauche + i * groupe + groupe / 2, y: hauteur - 8, 'text-anchor': 'middle' }, libelleMois(cat)));
  });

  return h('div', { class: 'pile', style: { gap: '10px' } },
    Legende(series),
    s('svg', { class: 'graphique', viewBox: `0 0 ${largeur} ${hauteur}`, role: 'img', 'aria-label': 'Histogramme des flux mensuels' },
      graduations, barres));
}

/** Anneau : segments [{ libelle, valeur, couleur, texte? }] */
export function Anneau({ segments, centre, sousCentre }) {
  const total = segments.reduce((acc, seg) => acc + seg.valeur, 0) || 1;
  const r = 70, c = 2 * Math.PI * r;
  let cumul = 0;
  const arcs = segments.map((seg) => {
    const longueur = (seg.valeur / total) * c;
    const arc = s('circle', { cx: 90, cy: 90, r, fill: 'none', stroke: seg.couleur, 'stroke-width': 22,
      'stroke-dasharray': `${Math.max(longueur - 2, 0)} ${c}`, 'stroke-dashoffset': -cumul, transform: 'rotate(-90 90 90)' },
      s('title', {}, `${seg.libelle} : ${seg.texte ?? seg.valeur}`));
    cumul += longueur;
    return arc;
  });
  return h('div', { class: 'donut-conteneur' },
    s('svg', { viewBox: '0 0 180 180', role: 'img', 'aria-label': 'Graphique en anneau' },
      s('circle', { cx: 90, cy: 90, r, fill: 'none', stroke: '#eef1f6', 'stroke-width': 22 }), arcs,
      s('text', { x: 90, y: 88, 'text-anchor': 'middle', style: 'font-size:17px;font-weight:700;fill:#101828' }, centre),
      s('text', { x: 90, y: 107, 'text-anchor': 'middle', style: 'font-size:11px;fill:#8a94a6' }, sousCentre)),
    h('div', { class: 'donut-legende' }, segments.map((seg) =>
      h('div', {}, h('i', { style: { background: seg.couleur } }), seg.libelle,
        h('b', {}, `${Math.round((seg.valeur / total) * 100)} %`)))));
}

/** Courbe d'évolution : points [{ x: 'AAAA-MM-JJ', y: centimes }] */
export function Courbe({ points, couleur = '#1d4ed8', hauteur = 220 }) {
  if (points.length < 2) return h('div', { class: 'vide' }, 'Pas assez d\'opérations pour tracer l\'évolution.');
  const largeur = 720, mg = { haut: 14, droite: 10, bas: 26, gauche: 56 };
  const zoneL = largeur - mg.gauche - mg.droite, zoneH = hauteur - mg.haut - mg.bas;
  const valeurs = points.map((p) => p.y);
  const mini = Math.min(0, ...valeurs), maxi = Math.max(...valeurs);
  const { max, pas } = echelle(maxi - mini);
  const bas = mini < 0 ? -Math.ceil(-mini / pas) * pas : 0;
  const haut = Math.max(bas + max, maxi);
  const x = (i) => mg.gauche + (i / (points.length - 1)) * zoneL;
  const y = (v) => mg.haut + zoneH - ((v - bas) / (haut - bas)) * zoneH;
  const trace = points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.y).toFixed(1)}`).join(' ');
  const aire = `${trace} L${x(points.length - 1)},${y(bas)} L${x(0)},${y(bas)} Z`;
  const nbGrad = Math.round((haut - bas) / pas);
  const graduations = Array.from({ length: nbGrad + 1 }, (_, i) => bas + i * pas).map((v) => s('g', {},
    s('line', { class: 'grille-ligne', x1: mg.gauche, x2: largeur - mg.droite, y1: y(v), y2: y(v), ...(v === 0 && bas < 0 ? { stroke: '#c2261d', 'stroke-dasharray': '4 4' } : {}) }),
    s('text', { x: mg.gauche - 8, y: y(v) + 4, 'text-anchor': 'end' }, formaterCompact(v))));
  const reperes = [0, Math.floor((points.length - 1) / 2), points.length - 1].map((i) =>
    s('text', { x: x(i), y: hauteur - 6, 'text-anchor': i === 0 ? 'start' : i === points.length - 1 ? 'end' : 'middle' },
      new Date(points[i].x).toLocaleDateString('fr-FR', { day: '2-digit', month: 'short' })));
  return s('svg', { class: 'graphique', viewBox: `0 0 ${largeur} ${hauteur}`, role: 'img', 'aria-label': 'Évolution du solde' },
    s('defs', {}, s('linearGradient', { id: 'degrade-courbe', x1: 0, x2: 0, y1: 0, y2: 1 },
      s('stop', { offset: '0%', 'stop-color': couleur, 'stop-opacity': '.22' }),
      s('stop', { offset: '100%', 'stop-color': couleur, 'stop-opacity': '0' }))),
    graduations,
    s('path', { d: aire, fill: 'url(#degrade-courbe)' }),
    s('path', { d: trace, fill: 'none', stroke: couleur, 'stroke-width': 2.5, 'stroke-linejoin': 'round' }),
    points.map((p, i) => s('circle', { cx: x(i), cy: y(p.y), r: 3, fill: '#fff', stroke: couleur, 'stroke-width': 2 },
      s('title', {}, `${p.x} : ${formaterCentimes(p.y)}`))),
    reperes);
}
