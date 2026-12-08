"""Kaynak okuma: her mantıksal kaynak, kaynaklar.json'daki yöntemle okunur.

Yöntemler: bekliyor (bağlantı henüz yok), dataiku (Dataiku veri kümesi), api (hat.api ile
genel REST okuyucu), dosya (CSV; sentetik veri provası ve yerel çalışma). Okunan ham tablo
arşive olduğu gibi yazılır; normalle ise alan adlarını eşler (alan_eslemesi; sonra aynı adlı iki
sütun kalırsa hata), değerlendirme sisteminin geniş biçimini uzun biçime alır
(genis_degerlendirme; kaynakta olmayan eşleme sütunu puanlanmamış sayılır), kaynak değerlerini
sözleşme kodlarına çevirir (deger_eslemesi, ör. {"brans": {"Trafik": "TRAFIK"}}), metin
tarihleri verilen biçimle çevirir (tarih_bicimi, ör. "%d.%m.%Y"; biçime uymayan metin ve sayı
olduğu gibi kalır, kapı KALDI verir) ve metin sayıyı kaynağın biçimiyle çevirir (sayi_bicimi
tr: 1.234,56; en: 1,234.56).
API ayarında {kesit} ve {cekim_tarihi} yer tutucuları kullanılabilir (hat.okuma.baglam).
"""
import io
import re

import pandas as pd

from avukat_perf import hazirlik, sema
from avukat_perf.kalite_tur import EN_KALIBI, TR_KALIBI, _metin
from hat import api
from hat.ayar import YONTEMLER

# Normalleştirmeyi belirleyen kaynak ayarları: arşivin bilgi.json'una yazılır (yeniden üretim).
NORMALLEME = ("alan_eslemesi", "genis_degerlendirme", "deger_eslemesi", "tarih_bicimi",
              "sayi_bicimi")


def _yer_tut(deger, baglam):
    if isinstance(deger, dict):
        return {anahtar: _yer_tut(alt, baglam) for anahtar, alt in deger.items()}
    if isinstance(deger, list):
        return [_yer_tut(alt, baglam) for alt in deger]
    if isinstance(deger, str):
        for anahtar, metin in baglam.items():
            deger = deger.replace("{" + anahtar + "}", metin)
    return deger


def cek(ayar, ortam, baglam):
    """Ham tablo; yöntem 'bekliyor' ise None."""
    yontem = ayar.get("yontem", "bekliyor")
    if yontem not in YONTEMLER:
        raise ValueError("bilinmeyen yöntem: {} ({})".format(yontem, ", ".join(YONTEMLER)))
    if yontem == "bekliyor":
        return None
    if yontem == "dataiku":
        return ortam.veri_kumesi_oku(ayar["dataiku"]["veri_kumesi"])
    if yontem == "api":
        return api.oku(_yer_tut(ayar["api"], baglam), ortam.gizli)
    dosya = ayar["dosya"]
    return pd.read_csv(io.BytesIO(ortam.dosya_oku(dosya["yol"])), dtype=str,
                       sep=dosya.get("ayirici", ","),
                       encoding=dosya.get("kodlama", "utf-8"), keep_default_na=False,
                       na_values=[""])


def _sayi(seri, bicim):
    """Metin sayıyı kaynağın biçimiyle çevirir (tr '1.234,56', en '1,234.56' -> 1234.56); yalnız
    kalıba uyan metin çevrilir. Sayı olarak gelen değer (API, Dataiku double) ve kalıba uymayan
    metin olduğu gibi kapıya gider; nokta silinerek 10-100 kat büyütülmez."""
    kalip, binlik, ondalik = (TR_KALIBI, ".", ",") if bicim == "tr" else (EN_KALIBI, ",", ".")

    def cevir(deger):
        if isinstance(deger, str) and re.match(kalip, deger):
            return float(deger.strip().replace(binlik, "").replace(ondalik, "."))
        return deger
    return seri.map(cevir)


def tarih_cevir(seri, bicim):
    """Biçim yalnız metne uygulanır; uymayan metin metin kalır, kapının ISO denetiminde durur.
    Sayı (ör. SAS gün sayısı 23000) da kalır ve kapıda durur (pandas 1970 yapardı)."""
    metin = seri.map(lambda deger: isinstance(deger, str))
    if not metin.any():
        return seri
    tarih = pd.to_datetime(seri.where(metin), format=bicim, errors="coerce")
    cevrilen = metin & tarih.notna()
    if (cevrilen | seri.isna()).all():
        return tarih
    return seri.astype(object).where(~cevrilen, tarih.astype(object))


def _deger_esle(seri, harita):
    """Haritadaki kaynak değeri sözleşme koduna çevrilir; sayı olarak gelen kod (1.0, 11) kapının
    metin biçimiyle ("1", "11") aranır. Haritada olmayan değer olduğu gibi kalır."""
    return seri.map(lambda deger: harita.get(_metin(deger), deger), na_action="ignore")


def normalle(ad, ham, ayar):
    """Ham tabloyu veri sözleşmesindeki alan adlarına ve biçimlere getirir.

    Kayıtsız yanıt (ör. API'den boş liste) sözleşme sütunlarıyla boş tablo olur; boşluğu kalite
    kapısı değerlendirir (zorunlu kaynakta KALDI, isteğe bağlıda UYARI).
    """
    if ham.empty and len(ham.columns) == 0:
        return pd.DataFrame(columns=sema.alanlar(ad))
    tablo = ham.rename(columns=ayar.get("alan_eslemesi") or {})
    cift = sorted(set(str(sutun) for sutun in tablo.columns[tablo.columns.duplicated()]))
    if cift:
        raise ValueError("{}: alan eşlemesinden sonra yinelenen sütun: {}".format(
            ad, ", ".join(cift)))
    genis = ayar.get("genis_degerlendirme")
    if genis:
        if not any(alan in tablo.columns for alan in genis):
            raise ValueError("{}: genis_degerlendirme sütunlarının hiçbiri yok".format(ad))
        tablo = hazirlik.degerlendirme_uzun(tablo.assign(**{
            alan: None for alan in genis if alan not in tablo.columns}), genis)
    for alan, harita in (ayar.get("deger_eslemesi") or {}).items():
        if alan in tablo.columns:
            tablo[alan] = _deger_esle(tablo[alan], harita)
    for alan, tur, _ in sema.KAYNAKLAR[ad]["alanlar"]:
        if alan not in tablo.columns:
            continue
        if tur == "sayi" and ayar.get("sayi_bicimi") in ("tr", "en"):
            tablo[alan] = _sayi(tablo[alan], ayar["sayi_bicimi"])
        if tur in ("tarih", "zaman") and ayar.get("tarih_bicimi"):
            tablo[alan] = tarih_cevir(tablo[alan], ayar["tarih_bicimi"])
    return tablo
