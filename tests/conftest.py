import pytest

from app import app
from db import veritabani_olustur


@pytest.fixture
def temiz_db(tmp_path):
    """Her test için izole ve temiz bir geçici SQLite veritabanı oluşturur."""
    app.config["TESTING"] = True
    app.config["DATABASE"] = str(tmp_path / "test.db")
    with app.app_context():
        veritabani_olustur()
        yield


@pytest.fixture
def client(temiz_db):
    """Temiz veritabanı ile hazır Flask test istemcisi döndürür."""
    with app.test_client() as test_client:
        yield test_client
