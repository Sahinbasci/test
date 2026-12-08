"""Çalışma manifesti: bir sonucun hangi kurallar, kaynak ayarları, kod ve ortamla üretildiği.

Her başarılı gecelik hesaptan ve dönem yayınından önce arşiv klasörüne
calisma/cekim_tarihi=<gün>/calisma=<kimlik>/manifest.json yazılır (üzerine yazılmaz). İçerik:
birleşik parametreler (params.json + ek), etkin kaynak ayarları (gizlinin yalnız adı; API başlık,
sorgu ve gövde değerleri ile adresteki kullanıcı:şifre@ maskelenir: gizli değer ayara elle
yazılmış olsa da silinmeyen arşive girmez), dosya bazında kod özetleri, Python, pandas ve NumPy
sürümleri. Ek ayar dosyası sonradan değişse de bir sonucun dayanağı buradan okunur.
"""
import json
import re
import sys

import pandas as pd

from avukat_perf import SURUM
from avukat_perf.sema import KAYNAKLAR
from avukat_perf.surum import hazirlik_surumu, hesap_surumu, kod_dosyalari
from hat.ayar import kaynak_ayari

GIZLI_BLOKLAR = ("basliklar", "sorgu", "govde")  # anahtar kalır, değer maskelenir


def _maskele(ayar):
    """Kaynak ayarının manifest kopyası: API başlık, sorgu ve gövde değerleri ile adresteki
    kullanıcı:şifre@ maskelenir (gizli değer ayara elle yazılmış olsa da arşive girmez)."""
    ayar = json.loads(json.dumps(ayar, default=str))
    api = ayar.get("api") or {}
    for blok in GIZLI_BLOKLAR:
        if isinstance(api.get(blok), dict):
            api[blok] = {ad: "***" for ad in api[blok]}
    for ad in ("adres", "adres_koku"):
        if isinstance(api.get(ad), str):
            api[ad] = re.sub(r"//[^/@]*@", "//***@", api[ad])
    return ayar


def olustur(tur, calisma_kimligi, kesit, params, ayarlar=None):
    """Çalışmanın dayanağı: birleşik parametreler (params.json + ek), etkin kaynak ayarları
    (gizlinin yalnız adı; başlık, sorgu ve adresteki değerler maskeli), dosya bazında kod özetleri
    ve ortam sürümleri.
    Ek ayar dosyası sonradan değişse de bir sonucun hangi kurallarla üretildiği buradan okunur."""
    return {"calisma_kimligi": calisma_kimligi, "tur": tur, "kesit": str(kesit),
            "kitaplik_surumu": SURUM, "hesap_surumu": hesap_surumu(params),
            "hazirlik_surumu": hazirlik_surumu(params), "kod_dosyalari": kod_dosyalari(),
            "params": params, "kaynaklar": None if ayarlar is None else {
                ad: _maskele(kaynak_ayari(ayarlar, ad)) for ad in KAYNAKLAR},
            "ortam": {"python": sys.version.split()[0], "pandas": pd.__version__,
                      "numpy": getattr(sys.modules.get("numpy"), "__version__", None)}}


def yaz(ortam, cekim_tarihi, calisma_kimligi, icerik):
    """Çalışmanın manifestini yazar (üzerine yazmaz), yolunu döndürür."""
    hedef = "calisma/cekim_tarihi={}/calisma={}/manifest.json".format(cekim_tarihi,
                                                                       calisma_kimligi)
    if ortam.arsiv_var(hedef):
        raise ValueError("manifest zaten var, üzerine yazılmaz: " + hedef)
    metin = json.dumps(icerik, ensure_ascii=False, default=str, indent=2, sort_keys=True)
    ortam.arsiv_yaz(hedef, metin.encode("utf-8"))
    return hedef
