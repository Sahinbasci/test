"""Duman testi: ayrı bir Dataiku senaryosunun "Python kodu çalıştır" adımına yapıştırılır.

Senaryo: AVUKAT_PERF_DUMAN · tetikleyici yok · tek adım: bu kod. Her yayından sonra
(Automation node'da bundle etkinleştirilince) ve Designer'da kurulumdan sonra elle ya da yayın
hattından çalıştırılır. Yalnız okur, hiçbir tabloya yazmaz, kaynakları okumaz, iş kuralı
içermez. Denetimler: kütüphane yüklenir; ayarlar klasöründeki params ve kaynaklar geçerlidir;
hattın yazdığı bütün veri kümeleri, yöntemi "dataiku" olan kaynakların veri kümeleri ve
klasörler projede vardır; gecelik ve dönem sonu senaryoları beklenen kimlikle vardır (tek yazıcı
denetimi buna dayanır); çalışma kaydı okunur. Her satır TAMAM ya da SORUN der; bir SORUN varsa
adım hata verir ve senaryo başarısız olur. İletiler satır verisi içermez.
"""
import dataiku

from avukat_perf import SURUM
from avukat_perf.params import dogrula as params_dogrula
from hat import ayar, gecmis, tek_yazici, veri_kumeleri
from hat.dataiku_ortam import DataikuOrtam

proje = dataiku.api_client().get_default_project()
ortam = DataikuOrtam()
sorunlar = []


def denetle(ad, is_):
    try:
        print("TAMAM ·", ad, "·", is_())
    except Exception as hata:  # her denetim ayrı raporlanır; sonuç en sonda topluca verilir
        sorunlar.append(ad)
        print("SORUN ·", ad, "·", type(hata).__name__, "·", str(hata)[:300])


def eksik_yoksa(beklenen, var, tur):
    eksik = sorted(set(beklenen) - set(var))
    if eksik:
        raise LookupError("{} eksik {}: {}".format(len(eksik), tur, ", ".join(eksik[:20])))
    return "{} {} var".format(len(set(beklenen)), tur)


def ayarlari_denetle():
    hatalar = params_dogrula(ayar.yukle(ortam, "params"))
    hatalar += ayar.dogrula(ayar.yukle(ortam, "kaynaklar"))
    if hatalar:
        raise ValueError("; ".join(hatalar[:5]))
    return "params ve kaynaklar geçerli"


def veri_kumelerini_denetle():
    kaynaklar = veri_kumeleri.kaynak_veri_kumeleri(ayar.yukle(ortam, "kaynaklar"))
    var = [oge["name"] for oge in proje.list_datasets()]
    return eksik_yoksa(veri_kumeleri.CIKTI + tuple(kaynaklar), var, "veri kümesi")


def klasorleri_denetle():
    var = [oge["name"] for oge in proje.list_managed_folders()]
    return eksik_yoksa(veri_kumeleri.KLASORLER, var, "klasör")


def senaryolari_denetle():
    var = [oge["id"] for oge in proje.list_scenarios()]
    return eksik_yoksa((tek_yazici.GECELIK, tek_yazici.DONEM_SONU), var, "senaryo")


def calisma_kaydini_denetle():
    son = gecmis.son_basarili_gece(ortam.tablo_oku("calisma_kaydi"))
    return "henüz başarılı gece yok" if son is None else "son başarılı gece " + str(
        son["calisma_kimligi"])


denetle("kütüphane", lambda: "sürüm " + SURUM)
denetle("ayar dosyaları", ayarlari_denetle)
denetle("veri kümeleri", veri_kumelerini_denetle)
denetle("klasörler", klasorleri_denetle)
denetle("senaryolar", senaryolari_denetle)
denetle("çalışma kaydı", calisma_kaydini_denetle)
if sorunlar:
    raise RuntimeError("Duman testi geçmedi: " + ", ".join(sorunlar))
print("Duman testi geçti.")
