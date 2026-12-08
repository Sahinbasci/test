"""Dönem sonu adımının yayımlayacağı dönemler, düzeltme kipi ve kaçan yayın alarmı.

Dönem sonu gecelik senaryonun 2. adımıdır ve her gece 1. adımdan sonra çalışır; iki adım aynı
senaryoda olduğu için hiçbir zaman aynı anda çalışmaz. Değişkenle istenen dönem (elle düzeltme,
hat/donem_degiskeni.py) her zaman denenir. Önceki ay kendiliğinden yalnız şu üçü birlikteyse
yayımlanır: henüz yayımlanmamış; sistem o ay canlıydı (ay sonundan önce başarılı gece var; ayın
ortasında canlıya geçince geçen ay arşiv öncesi veriyle yayımlanmaz); ay sonunu kapsayan başarılı
çekim var (dönem yayınındaki VERI_KAPSAMI kuralı). Böylece yayımlanmış ay her gece yeniden
hesaplanmaz, kaynak bekleyen gecede adım düşmez, ayın 1'i gecesi kalırsa ay sonraki başarılı
gecede yayımlanır. Atlanan dönem için not döner, hata verilmez. Günlük denetim aynı kuralla alarm
verir (donem_sonu_kacti).
"""
import pandas as pd

from avukat_perf import donem
from hat import calisma, gecmis


def _yayimlanan(puan_donem):
    if puan_donem is None or puan_donem.empty:
        return set()
    return set(puan_donem["donem"].astype(str))


def canli_miydi(kayit, donem_adi):
    """Dönem sonundan (dahil) önce başarılı gecelik çalışma var mı."""
    gece = gecmis.basarili_calismalar(kayit)
    if gece is None or gece.empty:
        return False
    gun = pd.to_datetime(gece["cekim_tarihi"]).dt.normalize()
    return bool((gun <= donem.kesit(donem_adi)).any())


def kapsandi_mi(kayit, donem_adi):
    """Dönem sonunu kapsayan (kesitten sonraki bir günde) başarılı çekim var mı."""
    son, _ = gecmis.son_basarili(kayit, "dosya", "2200-01-01")
    return bool((donem.veri_kapsami(son, donem_adi)["durum"] == "GECTI").all())


def yayimlanacak_donemler(degisken, simdi, kayit, puan_donem):
    """(yayımlanacak dönemler, atlanan dönem için notlar).

    degisken: "donem" proje değişkeninin bugün geçerli değeri (elle düzeltme) ya da None.
    """
    donemler = [degisken] if degisken else []
    onceki = donem.onceki_donem(simdi)
    if onceki in donemler or onceki in _yayimlanan(puan_donem):
        return donemler, []
    if not canli_miydi(kayit, onceki):
        return donemler, ["{}: ay sonundan önce başarılı gece yok (sistem bu ay canlı değildi); "
                          "kendiliğinden yayımlanmaz, gerekirse 'donem' değişkeniyle "
                          "yayımlanır.".format(onceki)]
    if not kapsandi_mi(kayit, onceki):
        return donemler, ["{}: ay sonunu kapsayan başarılı gece yok; sonraki başarılı gecede "
                          "yayımlanır.".format(onceki)]
    return donemler + [onceki], []


def duzeltme_kipi(degisken, kayit, simdi):
    """Elle düzeltme çalışmasında 1. adım (gecelik) kaynak okumadan atlanır mı: bugün geçerli
    'donem' değişkeni var ve bugünün gecelik çalışması zaten başarılı. Gündüz okuma ilk görülme
    günlerini kaydırmasın, yüklenmekte olan kaynak okunmasın; taze veri gerekiyorsa senaryo önce
    değişkensiz çalıştırılır."""
    if not degisken:
        return False
    son = gecmis.son_basarili_gece(kayit)
    if son is None:
        return False
    return pd.Timestamp(son["cekim_tarihi"]).normalize() == pd.Timestamp(simdi).normalize()


def donem_sonu_kacti(kayit, puan_donem, an=None):
    """Ayın 2'si ve sonrasında, sistemin canlı olduğu önceki ay hâlâ yayımlanmamış mı (gece
    kaldı, yayın kontrolü geçmedi ya da senaryo hiç çalışmadı; kendi e-postası gelmeyebilir).
    Günlük denetim senaryosu kullanır."""
    an = calisma.simdi() if an is None else pd.Timestamp(an)
    onceki = donem.onceki_donem(an)
    return bool(an.day >= 2 and canli_miydi(kayit, onceki)
                and onceki not in _yayimlanan(puan_donem))
