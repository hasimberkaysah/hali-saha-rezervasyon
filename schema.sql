CREATE TABLE IF NOT EXISTS kullanicilar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad_soyad TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    telefon TEXT,
    sifre_hash TEXT NOT NULL,
    rol TEXT NOT NULL DEFAULT 'kullanici',
    email_dogrulandi INTEGER NOT NULL DEFAULT 0,
    dogrulama_kodu TEXT,
    sifre_sifirlama_kodu TEXT,
    sifre_sifirlama_bitis TEXT,
    olusturma_tarihi TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sahalar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL,
    saatlik_fiyat INTEGER NOT NULL,
    aciklama TEXT,
    aktif INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS rezervasyonlar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    saha_id INTEGER NOT NULL,
    kullanici_id INTEGER NOT NULL,
    tarih TEXT NOT NULL,
    saat TEXT NOT NULL,
    durum TEXT NOT NULL DEFAULT 'rezervasyon onaylandı',
    olusturulma_tarihi TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (saha_id) REFERENCES sahalar (id),
    FOREIGN KEY (kullanici_id) REFERENCES kullanicilar (id)
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_aktif_rezervasyon
    ON rezervasyonlar (saha_id, tarih, saat)
    WHERE durum != 'iptal';
