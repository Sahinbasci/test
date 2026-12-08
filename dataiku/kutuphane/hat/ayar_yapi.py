"""Kaynak ayarının yapı denetimi (hat.ayar.dogrula ayrıntılı denetimden önce çağırır).

Ek dosyada blok yerine metin yazılırsa (ör. "dataiku": "veri_kumesi_adi") ayrıntılı denetim
anlaşılmaz bir hatayla düşmesin; iletisi hangi anahtarın sözlük olması gerektiğini söyler.
alan_eslemesi {kaynak sütunu: sözleşme alanı}. Kaynak düzeyinde hedef o kaynağın alanı olmalıdır;
sistem düzeyinde (bütün kaynaklarına uygulanır) sistemin kaynaklarından birinin alanı. Yazım
hatalı ya da başka kaynağın alanına giden hedef (ör. atama logunda "takip_tipi") kaynak
sütununu sessizce düşürürdü.
"""
from avukat_perf import sema

BLOKLAR = ("api", "dataiku", "dosya", "alan_eslemesi", "deger_eslemesi")
API_BLOKLARI = ("kimlik", "sayfalama")


def _blok_hatalari(blok, yer):
    if not isinstance(blok, dict):
        return [yer + " sözlük olmalı"]
    hatalar = ["{}.{} sözlük olmalı".format(yer, ad) for ad in BLOKLAR
               if blok.get(ad) is not None and not isinstance(blok[ad], dict)]
    api = blok.get("api")
    if isinstance(api, dict):
        hatalar += ["{}.api.{} sözlük olmalı".format(yer, ad) for ad in API_BLOKLARI
                    if api.get(ad) is not None and not isinstance(api[ad], dict)]
    return hatalar


def _hedef_hatalari(blok, sistem, yer, kaynak_adi=None):
    """kaynak_adi verilirse (kaynak düzeyi) hedef yalnız o kaynağın alanı olabilir."""
    adlar = [kaynak_adi] if kaynak_adi else [ad for ad, tanim in sema.KAYNAKLAR.items()
                                             if tanim["sistem"] == sistem]
    izinli = {alan for ad in adlar for alan in sema.alanlar(ad)}
    eslesme = blok.get("alan_eslemesi") or {}
    metin = "bu kaynağın alanı değil" if kaynak_adi else "bu sistemin kaynaklarında alan değil"
    return ["{}.alan_eslemesi: {} hedefi {}".format(yer, kaynak, metin)
            for kaynak, hedef in sorted(eslesme.items())
        if not str(kaynak).startswith("_") and hedef not in izinli]


def yapi_hatalari(ayarlar):
    """Yapı hataları listesi; boşsa ayrıntılı denetim güvenle çalışır."""
    if not isinstance(ayarlar, dict):
        return ["kaynaklar.json sözlük olmalı"]
    hatalar = []
    for bolum in ("sistemler", "kaynaklar"):
        bloklar = ayarlar.get(bolum, {})
        if not isinstance(bloklar, dict):
            hatalar.append(bolum + " sözlük olmalı")
            continue
        for ad, blok in sorted(bloklar.items()):
            if str(ad).startswith("_"):
                continue
            yer = bolum + "." + ad
            sistem = ad if bolum == "sistemler" else (sema.KAYNAKLAR.get(ad) or {}).get("sistem")
            hatalar += _blok_hatalari(blok, yer)
            if isinstance(blok, dict) and isinstance(blok.get("alan_eslemesi"), dict) and sistem:
                hatalar += _hedef_hatalari(blok, sistem, yer,
                                           ad if bolum == "kaynaklar" else None)
    return hatalar
