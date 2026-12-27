import os
import secrets
import smtplib
from email.message import EmailMessage


def kod_uret():
    """6 haneli güvenli doğrulama kodu üretir."""
    return f"{secrets.randbelow(1_000_000):06d}"


def mail_gonder(alici_email, konu, icerik):
    """SMTP ayarları varsa gerçek e-posta gönderir, yoksa terminale yazdırır."""
    gonderen = os.environ.get("MAIL_GONDEREN", "").strip()
    sifre = os.environ.get("MAIL_SIFRE", "").strip()

    if not gonderen or not sifre:
        print(f"[MAIL] Alıcı: {alici_email} | Konu: {konu} | İçerik: {icerik}")
        return False

    mesaj = EmailMessage()
    mesaj["Subject"] = konu
    mesaj["From"] = gonderen
    mesaj["To"] = alici_email
    mesaj.set_content(icerik)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as sunucu:
        sunucu.login(gonderen, sifre)
        sunucu.send_message(mesaj)

    return True
