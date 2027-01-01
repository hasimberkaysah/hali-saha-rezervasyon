import sqlite3
from pathlib import Path

from flask import current_app, g

SEMA_YOLU = Path(__file__).with_name("schema.sql")


def baglanti_al():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON ")
    return g.db


def baglanti_kapat(hata=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def veritabani_olustur():
    db = baglanti_al()
    db.executescript(SEMA_YOLU.read_text(encoding="utf-8"))
    db.commit()


def uygulamaya_bagla(app):
    app.teardown_appcontext(baglanti_kapat)
    with app.app_context():
        veritabani_olustur()
