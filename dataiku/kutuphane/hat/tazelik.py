"""Kaynak tazeliği: kaynağın kendi yenilenme zamanı okunur, saklanır ve yaşı denetlenir.

Başarılı okuma ile kaynağın yenilenmiş olması ayrı şeylerdir: kaynak hazırlama işi (ör. SAS
tablosunu güncelleyen iş) çalışmazsa aynı eski görüntü her gece okunur. Kaynak ayarında
tazelik_alani verilirse (ham tablodaki yenilenme, yükleme ya da kesit zamanı sütunu; alan
eşlemesinden önceki adıyla) en büyük değeri kaynak_zamani olarak çalışma kaydına yazılır; bizim
okuma anımız (baslangic) ayrı alandır. Çekim günü ile kaynak zamanının günü arasındaki fark
kalite.kaynak_en_cok_yas_gun'ü aşarsa BAYAT_KAYNAK KALDI: eski görüntü bugünün başarılı çekimi
sayılmaz. Sütun yoksa, boşsa ya da tarihe çevrilemiyorsa TAZELIK KALDI. Metin değer kaynağın
tarih_bicimi ile, yoksa ISO olarak okunur. tazelik_alani verilmemiş kaynakta denetim yapılmaz:
kaynak sözleşmesinde yenilenme zamanı alanı netleşince eklenir. Aynı görüntünün değişmeden
gelmesi tek başına hata sayılmaz (kaynak gerçekten değişmemiş olabilir). Boş tablo
denetlenmez: boşluğu kalite kapısı değerlendirir (isteğe bağlı kaynakta uyarı).
"""
import pandas as pd

from avukat_perf import kalite
from avukat_perf.kalite_tur import cevir
from avukat_perf.ortak import tek_gun
from hat import kaynak


def denetle(ad, ham, ayar, cekim, params):
    """(kaynak_zamani ya da None, kalite sonuç tablosu ya da None)."""
    alan = ayar.get("tazelik_alani")
    if not alan or ham.empty:  # boş tabloyu kalite kapısı değerlendirir (BOS_TABLO)
        return None, None
    deger = ham[alan] if alan in ham.columns else pd.Series([], dtype=object)
    if ayar.get("tarih_bicimi"):
        deger = kaynak.tarih_cevir(deger, ayar["tarih_bicimi"])
    deger = deger.reset_index(drop=True)
    zaman = cevir(deger, "zaman")
    dolu = deger.notna() & (deger.astype(str).str.strip() != "")  # boş hücre tek başına sorun değil
    if not dolu.any() or zaman[dolu].isna().any():
        satir = kalite.satir(ad, "TAZELIK", 1, aciklama="kaynak ayarındaki tazelik_alani "
                             "sütunu yok, tamamen boş ya da tarihe çevrilemeyen değer içeriyor; "
                             "kaynağın yenilenme zamanı bilinmiyor")
        return None, pd.DataFrame([satir], columns=kalite.SONUC)
    kaynak_zamani = zaman[dolu].max()
    yas = int((tek_gun(cekim) - kaynak_zamani.normalize()).days)
    sinir = params["kalite"]["kaynak_en_cok_yas_gun"]
    satir = kalite.satir(ad, "BAYAT_KAYNAK", max(yas, 0), sinir,
                         aciklama="kaynağın son yenilenmesinden bu yana geçen gün (çekim günü − "
                                  "kaynak zamanı); kaynak hazırlama işi çalışmamış olabilir")
    return kaynak_zamani, pd.DataFrame([satir], columns=kalite.SONUC)
