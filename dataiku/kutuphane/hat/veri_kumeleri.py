"""Dataiku'da önceden oluşturulacak veri kümeleri ve yönetilen klasörler.

Kurulum not defteri (dataiku/kontrol/kurulum.py) CIKTI'daki adları oluşturur: sonuç ve model
tabloları iki takımdır (_a, _b; hat/yuva.py). Hattın yazdığı tabloların bu listeyle aynı
olduğu testle denetlenir; ad değişirse liste de değişir.
Kaynak veri kümeleri (kaynak_*) kaynaklar.json'dan okunur, yalnız yöntemi "dataiku" olan
kaynaklar için gerekir.
"""
from avukat_perf.sema import KAYNAKLAR
from hat.ayar import kaynak_ayari
from hat.yuva import YUVALAR, fiziksel

KAYIT = ("calisma_kaydi", "kalite_sonucu")
GOZLEM = ("gozlem_esas", "gozlem_esas_yedek", "gozlem_dava", "gozlem_kosul", "gozlem_bakiye")
MODEL = ("model_dosya", "model_atama_donemi", "model_hareket", "model_bekleme",
         "model_degerlendirme", "model_avukat", "model_k2_goruntu")
SONUC = ("sonuc_tahsilat_avukat", "sonuc_tahsilat_grup", "sonuc_tahsilat_brans",
         "sonuc_portfoy",
         "sonuc_tahsilat_aylik", "sonuc_tahsilat_yillik", "sonuc_mevcut_degerlendirme",
         "sonuc_k1", "sonuc_k2", "sonuc_sure", "sonuc_sure_ozet", "sonuc_eposta",
         "sonuc_kalite_davranis_sutun", "sonuc_kalite_davranis_alt",
         "sonuc_puan_guncel", "sonuc_birlesik", "sonuc_aciklama")
OLAY = ("bayrak_olay", "olay_celiski")
DONEM = ("puan_donem", "birlesik_donem")
MANTIKSAL = KAYIT + GOZLEM + MODEL + SONUC + OLAY + DONEM  # kodun kullandığı adlar
# Dataiku'daki veri kümeleri: sonuç ve model tabloları iki takımdır (hat/yuva.py; ör. sonuc_k1_a).
CIKTI = KAYIT + GOZLEM + tuple(fiziksel(ad, yuva) for ad in MODEL + SONUC
                               for yuva in YUVALAR) + OLAY + DONEM
KONTROL = ("kontrol_tablo",)  # aktarım kontrolünün gidiş-dönüş tablosu
AYAR_KLASORU = "ayarlar"  # params.json, kaynaklar.json ve ek dosyaları
ARSIV_KLASORU = "ham_arsiv"  # ham arşiv (dosya sistemi bağlantılı yönetilen klasör)
DURUM_KLASORU = "kalici_depo"  # CIKTI tablolarının asıl kopyası (kalici_depo.py); bundle'a girmez
KLASORLER = (AYAR_KLASORU, ARSIV_KLASORU, DURUM_KLASORU)
DOSYA_KLASORU = "kaynak_dosyalari"  # yalnız yöntemi "dosya" olan kaynak varsa gerekir


def kaynak_veri_kumeleri(ayarlar):
    """kaynaklar.json içinde yöntemi "dataiku" olan kaynakların veri kümesi adları."""
    secili = [kaynak_ayari(ayarlar, ad) for ad in KAYNAKLAR]
    return sorted(ayar["dataiku"]["veri_kumesi"] for ayar in secili
                  if ayar.get("yontem") == "dataiku")
