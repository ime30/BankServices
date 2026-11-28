// Tests unitaires des fonctions pures du frontend (exécutés avec : node --test tests/js)
import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as F from '../../frontend/js/fonctionnel.js';

const OPS = Object.freeze([
  { type: 'DEPOT', montant: '1000.10', date: '2026-10-05 10:00:00', libelle: 'Salaire', solde_apres: '1000.10' },
  { type: 'RETRAIT', montant: '0.20', date: '2026-10-06 10:00:00', libelle: 'DAB', solde_apres: '999.90' },
  { type: 'VIREMENT_EMIS', montant: '500.00', date: '2026-11-02 10:00:00', libelle: 'Loyer', solde_apres: '499.90' },
]);

test('versCentimes est exact (pas d\'erreur de flottant)', () => {
  assert.equal(F.versCentimes('0.1') + F.versCentimes('0.2'), 30);
  assert.equal(F.versCentimes('12000.5'), 1200050);
  assert.equal(F.versCentimes('-3.05'), -305);
});

test('formaterCentimes', () => {
  assert.equal(F.formaterCentimes(123456789), '1 234 567,89 DA');
});

test('filter : par type et par période', () => {
  assert.equal(F.filtrerParType(OPS, 'RETRAIT').length, 1);
  assert.equal(F.filtrerParPeriode(OPS, '2026-11-01', '2026-11-30').length, 1);
  assert.equal(F.rechercherTexte(OPS, 'loyer').length, 1);
});

test('map : transformation pour l\'affichage', () => {
  const lignes = F.transformerPourAffichage(OPS);
  assert.equal(lignes[0].sens, 'credit');
  assert.equal(lignes[1].libelleType, 'Retrait');
});

test('reduce : totaux', () => {
  const t = F.calculerTotaux(OPS);
  assert.equal(t.DEPOT, 100010);
  assert.equal(t.debits, 50020);
  assert.equal(t.net, 100010 - 50020);
});

test('pureté : les entrées ne sont pas modifiées', () => {
  const copie = JSON.stringify(OPS);
  F.calculerTotaux(OPS); F.transformerPourAffichage(OPS); F.evolutionSolde(OPS);
  assert.equal(JSON.stringify(OPS), copie);
});

test('validerMontant', () => {
  assert.equal(F.validerMontant('12000').valide, true);
  assert.equal(F.validerMontant('12,5').centimes, 1250);
  assert.equal(F.validerMontant('-1').valide, false);
  assert.equal(F.validerMontant('1.234').valide, false);
  assert.equal(F.validerMontant('').valide, false);
});

test('pipe compose les fonctions', () => {
  const totalRetraits = F.pipe((ops) => F.filtrerParType(ops, 'RETRAIT'), F.sommeCentimes);
  assert.equal(totalRetraits(OPS), 20);
});
