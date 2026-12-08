"""Gecelik çalışma: AVUKAT_PERF_GECELIK senaryosunun 1. adımına yapıştırılır.

Senaryo: AVUKAT_PERF_GECELIK · tetikleyici: her gün 02:00 (Europe/Istanbul) · 1. adım ("Python
kodu çalıştır"): bu kod · 2. adım: donem_sonu.py. Akış (hat.akis.gecelik): kaynaklar
(kaynaklar.json'daki yönteme göre) → ham arşiv (ham_arsiv klasörü) → kalite kapısı → geçerse
ortak model, gözlemler, puanlar ve sonuç veri kümeleri. Bu adım iş kuralı içermez; yalnız
kütüphaneyi çağırır.

Karar KALDI ise hesap yapılmaz, son geçerli sonuç korunur ve adım hata vererek senaryoyu
başarısız işaretler (bildirim; ayrıntı Veri Durumu sayfasında); 2. adım çalışmaz.
KAYNAK_BEKLENIYOR hata değildir: zorunlu kaynaklar (çekirdek sistem dosya ve atama logları)
bağlanana kadar beklenen durumdur; dosya bazında tahsilat hareketi gelmezse yalnız Tahsilat sütunu
kaynak bekler. Ayarlar "ayarlar" yönetilen klasöründeki params.json ve kaynaklar.json; aynı
klasörde params_ek.json ya da kaynaklar_ek.json varsa üzerine birleştirilir (hat.ayar).
Düzeltme kipi: bugün için geçerli "donem" değişkeni varsa ve bugünün gecesi zaten başarılıysa bu
adım kaynak okumadan atlar, yalnız 2. adım (düzeltme yayını) çalışır (hat.donem_secimi).
"""
import dataiku

from hat import akis, ayar, calisma, donem_degiskeni, donem_secimi
from hat.dataiku_ortam import DataikuOrtam

ortam = DataikuOrtam()
degisken, _ = donem_degiskeni.secilen_donem(dataiku.get_custom_variables(), calisma.simdi())
kayit = ortam.tablo_oku("calisma_kaydi") if degisken else None
if donem_secimi.duzeltme_kipi(degisken, kayit, calisma.simdi()):
    print("Gecelik çalışma atlandı: düzeltme kipi ('donem' değişkeni: {}); bugünün gecesi zaten "
          "başarılı. Taze veri gerekiyorsa önce değişkensiz çalıştırın.".format(degisken))
else:
    ozet = akis.gecelik(ortam, ayar.yukle(ortam, "kaynaklar"), ayar.yukle(ortam, "params"))
    print("Gecelik çalışma:", ozet)
    if ozet["karar"] == "KALDI":
        raise RuntimeError("Kalite kapısı geçmedi; son geçerli sonuç korundu. Ayrıntı "
                           "kalite_sonucu veri kümesinde, çalışma " + ozet["calisma_kimligi"])
