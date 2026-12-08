"""Duman testi: ayrı bir Dataiku senaryosunun "Python kodu çalıştır" adımına yapıştırılır.

Senaryo: AVUKAT_PERF_DUMAN · tetikleyici yok · tek adım: bu kod. Her yayından sonra
(Automation node'da bundle etkinleştirilince) ve Designer'da kurulumdan sonra (web uygulaması
kurulduktan sonra) elle ya da yayın hattından çalıştırılır. Önce web uygulamasının arka ucunu
yeniden başlatır: yeni kütüphane ancak böyle yüklenir (açık istekler kesilir; gündüz teşhis için
çalıştırırken bunu bilin). Veri kümelerine yazmaz, kaynakları okumaz, iş kuralı içermez.
Denetimler: kütüphane yüklenir; ayarlar klasöründeki params ve kaynaklar geçerlidir; hattın
yazdığı bütün veri kümeleri, yöntemi "dataiku" olan kaynakların veri kümeleri ve klasörler
projede vardır; senaryolar beklenen kimlikle vardır ve dönem sonu artık ayrı senaryo değildir
(gecelik senaryonun 2. adımı; eski senaryo kalırsa ikisi aynı anda çalışıp çalışma kaydını
bozabilir); çalışma kaydı okunur; en sonda arka uç çalışıyordur. Her satır TAMAM ya da SORUN
der; bir SORUN varsa adım hata verir ve senaryo başarısız olur. İletiler satır verisi içermez.
"""
import time

import dataiku

from avukat_perf import SURUM
from avukat_perf.params import dogrula as params_dogrula
from hat import ayar, gecmis, veri_kumeleri
from hat.dataiku_ortam import DataikuOrtam

SENARYOLAR = ("AVUKAT_PERF_GECELIK", "AVUKAT_PERF_DENETIM", "AVUKAT_PERF_DUMAN")
ESKI_SENARYO = "AVUKAT_PERF_DONEM_SONU"
WEB_UYGULAMASI = "avukat_performans"
BEKLEME_SN, ARALIK_SN = 90, 3  # arka ucun açılmasını bekleme süresi ve yoklama aralığı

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


def _alan(oge, ad):
    return oge.get(ad) if isinstance(oge, dict) else getattr(oge, ad, None)


def web_uygulamasi():
    """Adı WEB_UYGULAMASI olan tek web uygulaması (başka uygulamaya dokunulmaz)."""
    eslesen = [oge for oge in proje.list_webapps() if _alan(oge, "name") == WEB_UYGULAMASI]
    if len(eslesen) != 1:
        raise LookupError("adı {} olan {} web uygulaması var; tam bir tane olmalı".format(
            WEB_UYGULAMASI, len(eslesen)))
    return proje.get_webapp(_alan(eslesen[0], "id"))


def arka_ucu_yeniden_baslat():
    uygulama = web_uygulamasi()
    baslat = getattr(uygulama, "start_or_restart_backend", None) or uygulama.restart_backend
    is_ = baslat()
    if hasattr(is_, "wait_for_result"):
        is_.wait_for_result()
    return WEB_UYGULAMASI + " yeniden başlatıldı"


def arka_ucu_denetle():
    uygulama, bitis = web_uygulamasi(), time.time() + BEKLEME_SN
    while not uygulama.get_state().running:
        if time.time() > bitis:
            raise RuntimeError("arka uç {} sn içinde açılmadı; web uygulamasının Logs "
                               "sekmesine bakın".format(BEKLEME_SN))
        time.sleep(ARALIK_SN)
    return WEB_UYGULAMASI + " arka ucu çalışıyor"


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
    if ESKI_SENARYO in var:
        raise LookupError("{} senaryosu silinmeli: dönem sonu artık AVUKAT_PERF_GECELIK'in 2. "
                          "adımıdır".format(ESKI_SENARYO))
    return eksik_yoksa(SENARYOLAR, var, "senaryo")


def calisma_kaydini_denetle():
    son = gecmis.son_basarili_gece(ortam.tablo_oku("calisma_kaydi"))
    return "henüz başarılı gece yok" if son is None else "son başarılı gece " + str(
        son["calisma_kimligi"])


denetle("arka uç yeniden başlatma", arka_ucu_yeniden_baslat)
denetle("kütüphane", lambda: "sürüm " + SURUM)
denetle("ayar dosyaları", ayarlari_denetle)
denetle("veri kümeleri", veri_kumelerini_denetle)
denetle("klasörler", klasorleri_denetle)
denetle("senaryolar", senaryolari_denetle)
denetle("çalışma kaydı", calisma_kaydini_denetle)
denetle("arka uç", arka_ucu_denetle)
if sorunlar:
    raise RuntimeError("Duman testi geçmedi: " + ", ".join(sorunlar))
print("Duman testi geçti.")
