import os
import tempfile

os.environ["DATABASE"] = os.path.join(tempfile.mkdtemp(),"test.db")


import pytest

from app import app
from db import baglanti_al


@pytest.fixture
def temiz_db():
    """Her testten önce tabloları boşaltır"""
    with app.app_context():
        db = baglanti_al()
        db.executescript("DELETE FROM rezervasyonlar; DELETE FROM sahalar ;" \
        " DELETE FROM kullanicilar;")
        db.commit()
        yield db
