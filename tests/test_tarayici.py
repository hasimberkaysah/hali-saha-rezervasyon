import uuid

from playwright.sync_api import expect, sync_playwright

ADRES = "http://127.0.0.1:5000"


def test_ana_sayfa():
    """Ana sayfanın başlığı ve ana karşılama metni görünür olmalıdır."""
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()
        sayfa.goto(ADRES)
        expect(sayfa).to_have_title("Anasayfa - Halı Saha Rezervasyon")
        expect(sayfa.get_by_role("heading", name="Halı Saha Rezervasyon Sistemi")).to_be_visible()
        tarayici.close()


def test_sahalar_sayfasi_baglantisi():
    """Menüdeki Sahalar bağlantısı saha listesi sayfasını açmalıdır."""
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()
        sayfa.goto(ADRES)
        sayfa.get_by_role("link", name="Sahalar", exact=True).click()
        expect(sayfa).to_have_url(ADRES + "/sahalar")
        expect(sayfa.get_by_role("heading", name="Sahalar")).to_be_visible()
        tarayici.close()


def test_kayit_formu_uyusmayan_sifre_hata_gosterir():
    """Uyuşmayan şifre ile kayıt denendiğinde hata mesajı ve girilen ad korunmalıdır."""
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()
        sayfa.goto(ADRES + "/kayit")
        sayfa.get_by_label("Ad Soyad *").fill("Deneme Kullanıcı")
        sayfa.get_by_label("E-posta *").fill("uyusmayan@ornek.com")
        sayfa.get_by_label("Şifre *", exact=True).fill("sifre123")
        sayfa.get_by_label("Şifre Tekrar *").fill("farkli123")
        sayfa.get_by_role("button", name="Kayıt Ol").click()
        expect(sayfa.get_by_text("Girilen şifreler birbiriyle uyuşmuyor.")).to_be_visible()
        expect(sayfa.get_by_label("Ad Soyad *")).to_have_value("Deneme Kullanıcı")
        tarayici.close()


def test_kayit_olunca_dogrulama_sayfasina_yonlendirir():
    """Geçerli kayıt sonrası kullanıcı e-posta doğrulama ekranına yönlendirilmelidir."""
    benzersiz_email = f"e2e_{uuid.uuid4().hex[:8]}@ornek.com"
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()
        sayfa.goto(ADRES + "/kayit")
        sayfa.get_by_label("Ad Soyad *").fill("Test Üye")
        sayfa.get_by_label("E-posta *").fill(benzersiz_email)
        sayfa.get_by_label("Şifre *", exact=True).fill("gizli123")
        sayfa.get_by_label("Şifre Tekrar *").fill("gizli123")
        sayfa.get_by_role("button", name="Kayıt Ol").click()
        expect(sayfa.get_by_role("heading", name="E-posta Doğrulama")).to_be_visible()
        tarayici.close()


def test_girissiz_profil_giris_sayfasina_yonlendirir():
    """Giriş yapmadan profil sayfasına giden kullanıcı giriş ekranına yönlendirilmelidir."""
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()
        sayfa.goto(ADRES + "/profil")
        expect(sayfa).to_have_url(ADRES + "/giris")
        expect(sayfa.get_by_role("heading", name="Giriş Yap")).to_be_visible()
        tarayici.close()


def test_giris_sayfasindan_sifremi_unuttum_acilir():
    """Giriş sayfasındaki Şifremi Unuttum bağlantısı ilgili formu açmalıdır."""
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        sayfa = tarayici.new_page()
        sayfa.goto(ADRES + "/giris")
        sayfa.get_by_role("link", name="Şifremi Unuttum").click()
        expect(sayfa).to_have_url(ADRES + "/sifremi-unuttum")
        expect(sayfa.get_by_role("heading", name="Şifremi Unuttum")).to_be_visible()
        tarayici.close()
