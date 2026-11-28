import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.donnees.depot_sql import DepotSQL, ouvrir_connexion  # noqa: E402
from backend.poo.banque import Banque  # noqa: E402


@pytest.fixture
def banque(tmp_path):
    """Banque neuve sur une base SQLite temporaire (isolée pour chaque test)."""
    depot = DepotSQL(ouvrir_connexion(tmp_path / "test.db"))
    yield Banque(depot)
    depot.fermer()


@pytest.fixture
def client_et_comptes(banque):
    client = banque.ajouter_client("Benali", "Amina", "amina@test.dz", "0550123456", "Alger")
    courant = banque.creer_compte(client.id, "COURANT", "50000", decouvert_autorise="20000")
    epargne = banque.creer_compte(client.id, "EPARGNE", "100000", taux_interet="3", plafond_retrait="30000")
    return client, courant, epargne


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    """Client HTTP de test FastAPI sur une base temporaire peuplée."""
    from fastapi.testclient import TestClient
    from backend.seed import initialiser

    chemin = tmp_path / "api.db"
    monkeypatch.setenv("BANKSERVICES_DB", str(chemin))
    initialiser(chemin=chemin)
    from backend.api.main import app
    return TestClient(app)
