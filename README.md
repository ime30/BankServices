# BankServices — Application Web de gestion des services bancaires

> Module **Génie Logiciel — Paradigmes de programmation** · TP de conception et réalisation
> Réalisé par **BOUTBEL Wail Abdennour** et **BOUROUGA Khaled Abdelkarim** (Groupe GL1)
> Dépôt : https://github.com/ime30/BankServices
> Simulateur pédagogique utilisant **exclusivement des données fictives**.

BankServices permet de gérer des clients, leurs comptes bancaires (courants et épargne) et les opérations
courantes (dépôt, retrait, virement), puis de consulter l'historique et des statistiques.
Le projet montre comment **six paradigmes de programmation coexistent** dans une même application :
impératif, procédural, orienté objet, fonctionnel, déclaratif et événementiel.

![Tableau de bord](docs/captures/01-tableau-de-bord.png)

---

## Sommaire
1. [Fonctionnalités](#1-fonctionnalités)
2. [Technologies](#2-technologies)
3. [Installation et exécution](#3-installation-et-exécution)
4. [Tests unitaires](#4-tests-unitaires)
5. [Structure du projet](#5-structure-du-projet)
6. [Paradigmes utilisés](#6-paradigmes-utilisés)
7. [Diagramme de classes](#7-diagramme-de-classes)
8. [API REST](#8-api-rest)
9. [Données fictives](#9-données-fictives)
10. [Rapport](#10-rapport)
11. [Auteurs](#11-auteurs)

---

## 1. Fonctionnalités

| Module | Fonctionnalités |
|---|---|
| **1 — Clients** | Ajouter, modifier, consulter la fiche, rechercher (nom, email, téléphone, n° de compte), lister |
| **2 — Comptes** | Créer un compte courant / épargne, l'associer à un client, consulter solde et informations, distinguer les deux types |
| **3 — Opérations** | Dépôt, retrait, virement entre deux comptes, vérification du solde disponible, enregistrement dans l'historique |
| **4 — Statistiques** | Opérations d'un compte, filtres par type et par date, totaux des dépôts / retraits, graphiques et tableaux, frais simulés, export CSV |

Règles métier respectées (section 5 de l'énoncé) : plusieurs comptes par client, numéro de compte unique,
dépôt strictement positif, retrait limité au solde (sauf découvert défini), virement entre comptes distincts et
**atomique**, enregistrement de chaque opération validée, **précision décimale** (Decimal + centimes entiers),
messages d'erreur compréhensibles.

## 2. Technologies

| Composant | Technologie |
|---|---|
| Interface Web | HTML5, CSS3, JavaScript (modules ES, sans framework, graphiques SVG faits main) |
| Backend | Python 3.10+ / FastAPI / Uvicorn |
| Base de données | SQLite (créée automatiquement) |
| Tests | Pytest (+ `node --test` pour les fonctions JavaScript) |
| Versionnement | Git / GitHub |

## 3. Installation et exécution

### Prérequis
- **Python 3.10 ou plus récent** — vérifier avec `python --version`
- Git (pour cloner le dépôt)
- *(facultatif)* Node.js 18+ pour lancer les tests JavaScript

### Windows (PowerShell)
```powershell
git clone https://github.com/ime30/BankServices.git
cd BankServices
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```
> Si PowerShell refuse d'activer l'environnement : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`,
> ou utilisez directement `.\.venv\Scripts\python run.py`.

### Linux / macOS
```bash
git clone https://github.com/ime30/BankServices.git
cd BankServices
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

`run.py` crée et remplit la base de données fictive au premier lancement, démarre le serveur et ouvre
le navigateur sur **http://127.0.0.1:8000**. Arrêt : `Ctrl + C`.

| Commande | Effet |
|---|---|
| `python run.py` | Démarre l'application (crée la base si nécessaire) |
| `python run.py --reset` | Régénère la base de données fictive |
| `python run.py --port 8080` | Utilise un autre port |
| `python -m backend.seed --reset` | Régénère uniquement la base |
| `python -m backend.paradigmes.imperatif` | Exécute l'exemple de l'énoncé (50 000 DA − 12 000 DA) dans la console |

Documentation interactive de l'API (Swagger) : **http://127.0.0.1:8000/docs**

## 4. Tests unitaires

```bash
python -m pytest -v          # 52 tests : parties A à E, 9 règles métier, API
node --test tests/js         # 8 tests des fonctions pures JavaScript (facultatif)
```

| Fichier | Contenu |
|---|---|
| `tests/test_imperatif_procedural.py` | Parties A et B : exemple de l'énoncé, `verifierMontant`, `effectuerDepot`, `effectuerRetrait`, `calculerTotalOperations`… |
| `tests/test_poo.py` | Partie C : héritage, encapsulation, polymorphisme + **les 9 règles fonctionnelles** (atomicité du virement, rollback…) |
| `tests/test_fonctionnel_api.py` | Partie D (filter/map/reduce, pureté), partie E (SQL = reduce, contraintes CHECK), API de bout en bout |
| `tests/js/fonctionnel.test.mjs` | Fonctions pures du frontend (centimes exacts, totaux, validation) |

## 5. Structure du projet

```
BankServices/
├── run.py                          # point d'entrée : base + serveur + navigateur
├── requirements.txt
├── backend/
│   ├── paradigmes/
│   │   ├── imperatif.py            # Partie A — variables, conditions, boucles
│   │   ├── procedural.py           # Partie B — calculerSolde(), verifierMontant(), ...
│   │   └── fonctionnel.py          # Partie D — fonctions pures, filter/map/reduce
│   ├── poo/                        # Partie C — POO
│   │   ├── client.py               # Client
│   │   ├── compte.py               # CompteBancaire (abstraite), CompteCourant, CompteEpargne
│   │   ├── transaction.py          # Transaction, TypeOperation
│   │   ├── banque.py               # Banque (façade métier)
│   │   └── exceptions.py           # hiérarchie d'erreurs métier
│   ├── donnees/                    # Partie E — déclaratif (SQL)
│   │   ├── schema.sql              # tables, contraintes CHECK, vues
│   │   └── depot_sql.py            # requêtes SQL, transactions atomiques
│   ├── api/main.py                 # API REST FastAPI + service de l'interface
│   └── seed.py                     # génération des données fictives
├── frontend/                       # Parties E et F — interface Web
│   ├── index.html                  # structure déclarative
│   ├── css/styles.css
│   └── js/
│       ├── app.js                  # Partie F — gestionnaires d'événements, pages
│       ├── evenements.js           # Partie F — bus d'événements (publication/abonnement)
│       ├── composants.js           # Partie E — composants déclaratifs (Tableau, Formulaire)
│       ├── fonctionnel.js          # Partie D — fonctions pures côté client
│       ├── graphiques.js           # graphiques SVG
│       └── api.js                  # appels HTTP (fetch)
├── data/donnees_fictives.json      # clients et comptes fictifs
├── tests/                          # tests unitaires Pytest + Node
└── docs/
    ├── Rapport_BankServices.pdf    # rapport (8 pages)
    ├── rapport.html                # source du rapport
    ├── diagramme_classes.png/.svg  # diagramme de classes UML
    ├── generer_diagramme.py
    └── captures/                   # captures d'écran
```

## 6. Paradigmes utilisés

| Paradigme | Fonctionnalité réalisée | Fichier / classe / fonction | Justification |
|---|---|---|---|
| **Impératif** | Calcul du solde, validation d'un retrait, acceptation/refus, totaux par boucle, simulateur pas à pas | `backend/paradigmes/imperatif.py` — `calculer_solde_imperatif()`, `traiter_retrait_imperatif()`, `calculer_totaux_imperatif()` | Règles = suites d'étapes avec conditions et boucles ; contrôle explicite du flux |
| **Procédural** | Fonctions métier réutilisables | `backend/paradigmes/procedural.py` — `calculerSolde()`, `verifierMontant()`, `effectuerDepot()`, `effectuerRetrait()`, `calculerTotalOperations()` | Paramètres clairs, résultat exploitable, réutilisation et testabilité |
| **Orienté objet** | Modèle bancaire, règle de retrait par type de compte | `backend/poo/` — `Client`, `CompteBancaire`, `CompteCourant`, `CompteEpargne`, `Transaction`, `Banque` | Encapsulation du solde, héritage, polymorphisme de `regle_retrait()` |
| **Fonctionnel** | Filtres, affichage, totaux, statistiques, frais simulés | `backend/paradigmes/fonctionnel.py`, `frontend/js/fonctionnel.js` — `filter()`, `map()`, `reduce()`, `composer()` | Fonctions pures sans effet de bord, composables, faciles à tester |
| **Déclaratif** | Schéma, contraintes, agrégations SQL, HTML/CSS, composants configurés | `backend/donnees/schema.sql`, `depot_sql.py`, `frontend/index.html`, `js/composants.js` | On décrit le résultat, le moteur choisit comment le produire |
| **Événementiel** | Clic « Déposer », formulaires, messages, actualisation du solde, recherche/filtres | `frontend/js/app.js`, `frontend/js/evenements.js` | L'interface réagit aux actions de l'utilisateur |

La page **« Paradigmes utilisés »** de l'application reprend ce tableau.

## 7. Diagramme de classes

![Diagramme de classes](docs/diagramme_classes.png)

Régénération : `python docs/generer_diagramme.py` (produit `docs/diagramme_classes.svg`).

## 8. API REST

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/clients?q=` | Lister / rechercher les clients |
| POST | `/api/clients` | Ajouter un client |
| GET / PUT | `/api/clients/{id}` | Fiche / modification d'un client |
| GET / POST | `/api/comptes` | Lister / créer des comptes (`?type=COURANT\|EPARGNE`) |
| GET | `/api/comptes/{id}` · `/solde` · `/operations` · `/frais` | Informations, solde, opérations filtrées, frais simulés |
| PUT | `/api/comptes/{id}/client` | Associer un compte à un client |
| POST | `/api/operations/depot` · `/retrait` · `/virement` | Opérations bancaires |
| GET | `/api/operations?compte_id=&type=&date_debut=&date_fin=` | Historique filtré |
| GET | `/api/statistiques?compte_id=` | Statistiques (SQL + fonctionnel) |
| POST | `/api/simulation/retrait` | Simulateur impératif (Partie A) |

Erreurs : réponse JSON `{"detail": "message compréhensible"}` avec un code HTTP adapté
(404 introuvable, 409 solde insuffisant, 422 données invalides).

## 9. Données fictives

`data/donnees_fictives.json` contient 8 clients et 12 comptes **fictifs**. Au premier lancement, `backend/seed.py`
génère environ 140 opérations sur les 6 derniers mois en passant par les **mêmes règles métier** que l'application
(les opérations refusées ne sont pas enregistrées). Générateur déterministe : mêmes données à chaque `--reset`.

## 10. Rapport

Le rapport (8 pages) est dans [`docs/Rapport_BankServices.pdf`](docs/Rapport_BankServices.pdf) : présentation,
choix techniques, diagramme de classes, tableau des paradigmes, règles et tests, captures d'écran, analyse
comparative et réponses à toutes les questions de l'énoncé.

Pour le modifier (par exemple les noms des étudiants), éditer `docs/rapport.html` puis régénérer le PDF avec
Microsoft Edge ou Google Chrome :

```powershell
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless --no-pdf-header-footer --print-to-pdf="$PWD\docs\Rapport_BankServices.pdf" "$PWD\docs\rapport.html"
```
(ou ouvrir `docs/rapport.html` dans le navigateur → Imprimer → Enregistrer au format PDF, sans en-têtes ni pieds de page).

## 11. Auteurs

| Étudiant | Groupe |
|---|---|
| **BOUTBEL** Wail Abdennour | GL1 |
| **BOUROUGA** Khaled Abdelkarim | GL1 |

Module Génie Logiciel — Paradigmes de programmation · Remise : 28/11/2026
