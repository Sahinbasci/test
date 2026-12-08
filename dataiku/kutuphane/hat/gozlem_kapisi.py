"""Gözlem kapısı: gözlemi günceller, tek gecelik hatalı kaynak görüntüsünün gözleme kalıcı
girmesini önler.

Gözlem yalnız eklenir ve ilk görülme kalıcıdır: kaynak bir gece hatalı gelirse (bütün açık
bakiyeler 0, esas alanında yer tutucu) o gecenin izi sonradan düzeltilemezdi. Bu yüzden önceki
başarılı çekim varken bir gecede ilk kez görülen anahtarlar görüntüdeki dosyaların
kalite.sicrama_orani'ndan ve sicrama_en_az'dan fazlaysa gece hiçbir şey yazmadan durur
(GOZLEM_SICRAMASI). İlk çekim ve ilk kez kurulan gözlem tablosu denetlenmez. Meşru bir toplu
olayda (ör. toplu kapanış) o çekimin günü kalite.sicrama_onay_gunu'na yazılır. Esas
numarası rakam içermiyorsa ("-", "YOK") yer tutucudur, boş sayılır. İleti satır değeri içermez.
"""
from avukat_perf import gozlem
from avukat_perf.ortak import tek_gun

ESAS_GOZLEMLERI = ("gozlem_esas", "gozlem_esas_yedek", "gozlem_dava")


class GozlemSicramasi(Exception):
    """Bir gecede ilk kez görülen anahtarlar beklenmeyecek kadar çok."""


def _yer_tutucu_bos(goruntu, deger):
    """Rakam içermeyen değer boş sayılır (esas numarası en az bir rakam taşır)."""
    metin = goruntu[deger].astype(str)
    return goruntu.assign(**{deger: goruntu[deger].where(
        goruntu[deger].isna() | metin.str.contains(r"\d"))})


def denetle(ad, mevcut, yeni, goruntu, onceki_tarih, cekim, kalite):
    """Sıçrama sınırı aşılırsa GozlemSicramasi verir."""
    if onceki_tarih is None or mevcut is None or mevcut.empty:
        return
    onay = kalite.get("sicrama_onay_gunu")
    if onay and tek_gun(onay) == tek_gun(cekim):
        return
    eklenen = len(yeni) - len(mevcut)
    aday = int(goruntu["dosya_no"].nunique())
    sinir = max(kalite["sicrama_en_az"], kalite["sicrama_orani"] * aday)
    if eklenen > sinir:
        raise GozlemSicramasi(
            "GOZLEM_SICRAMASI: {} bir gecede {} yeni kayıt ({} dosyanın %{:.0f}'i; sınır {:.0f}). "
            "Kaynak verisini denetleyin; meşru toplu bir olaysa kalite.sicrama_onay_gunu "
            "= {} yazılır.".format(ad, eklenen, aday, 100.0 * eklenen / max(aday, 1), sinir,
                                   str(tek_gun(cekim).date())))


def guncelle(ad, mevcut, goruntu, deger, cekim, onceki_tarih, kaynak_tarihi, kalite):
    """gozlem.guncelle; esas gözlemlerinde yer tutucu boş sayılır; sonra sıçrama denetlenir."""
    if ad in ESAS_GOZLEMLERI:
        goruntu = _yer_tutucu_bos(goruntu, deger)
    yeni = gozlem.guncelle(mevcut, goruntu, "dosya_no", deger, cekim, onceki_tarih,
                           kaynak_tarihi)
    denetle(ad, mevcut, yeni, goruntu, onceki_tarih, cekim, kalite)
    return yeni
