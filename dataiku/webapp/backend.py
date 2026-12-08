"""Dataiku Standard web uygulaması arka ucu (Python sekmesine yapıştırılır).

Sonuç veri kümelerini okur, arayuz.sunum ile sayfa verisini hazırlar, JSON döndürür. İş
kuralı içermez. Tablolar ve parametreler beş dakikalık önbellekte tutulur; bir tablo
okunamadıysa (bağlantı, yetki) okuma YENIDEN_SN sonra yeniden denenir ve okunamayan tablolar
üst şeritte söylenir (kesinti "henüz sonuç yok" gibi görünmez). Parametreler "ayarlar"
yönetilen klasöründeki params.json ve varsa params_ek.json dosyasından okunur (hat.ayar).
Dataiku bu sekmeye Flask uygulamasını "app" adıyla verir; kodda UYGULAMA olarak alınır. Parametre
dosyası okunamaz ya da geçersizse tablolar okunmaz, her sayfa nedeni söyleyen bir JSON hatası
döner ve okuma YENIDEN_SN sonra yeniden denenir.
Uç: GET /api/sayfa?ad=genel|avukat|sure|kurallar|veri [&kod=AV-01] [&kriter=&seviye=&avukat=]
"""
import threading
import time

from flask import jsonify, request

from arayuz import sunum
from avukat_perf.params import dogrula
from hat import ayar, yuva
from hat.dataiku_ortam import DataikuOrtam

UYGULAMA = globals()["app"]  # Dataiku'nun verdiği Flask uygulaması
ORTAM = DataikuOrtam()
ONBELLEK = {"zaman": 0.0, "tablolar": None, "params": None, "okunamayan": [], "hata": None}
ONBELLEK_KILIDI = threading.RLock()
ONBELLEK_SN = 300
YENIDEN_SN = 15  # okunamayan tablo varken önbellek süresi


@UYGULAMA.after_request
def hassas_yanit(yanit):
    """Performans verisi ve hata yanıtları ortak HTTP önbelleğinde tutulmaz."""
    if request.path.startswith("/api/"):
        yanit.headers["Cache-Control"] = "no-store"
    return yanit


def _oku(ad, okunamayan):
    """Bir tablonun okunamaması bütün sayfaları düşürmez; o tablo yokmuş gibi gösterilir ve
    adı okunamayan listesine eklenir."""
    try:
        return ORTAM.tablo_oku(ad)
    except Exception as hata:  # bağlantı ya da yetki: ayrıntı arka uç günlüğünde
        print("tablo okunamadı: {} ({}: {})".format(ad, type(hata).__name__, hata))
        okunamayan.append(ad)
        return None


def _parametre():
    """(params, None) ya da (None, ekranda gösterilecek neden)."""
    try:
        params = ayar.yukle(ORTAM, "params")
    except Exception as hata:  # okunamadı ya da JSON bozuk: ayrıntı arka uç günlüğünde
        print("parametre okunamadı: {}: {}".format(type(hata).__name__, hata))
        return None, "Parametre dosyası okunamadı ({}).".format(type(hata).__name__)
    hatalar = dogrula(params)
    return (None, "Parametre dosyası geçersiz: " + "; ".join(hatalar[:3])) if hatalar \
        else (params, None)


def _veri():
    # Okuma tamamlanmadan yeni tabloyu eski kurallarla erişilebilir yapma.
    with ONBELLEK_KILIDI:
        sure = YENIDEN_SN if ONBELLEK["okunamayan"] or ONBELLEK["hata"] else ONBELLEK_SN
        if time.time() - ONBELLEK["zaman"] > sure:
            params, hata = _parametre()
            okunamayan = []
            # Sonuç tabloları son başarılı gecenin takımından (hat/yuva.py).
            tablolar = None if hata else yuva.hepsini_oku(lambda ad: _oku(ad, okunamayan),
                                                          sunum.TABLOLAR)
            ONBELLEK.update(tablolar=tablolar, params=params, okunamayan=okunamayan, hata=hata,
                            zaman=time.time())
        return ONBELLEK["tablolar"], ONBELLEK["params"], ONBELLEK["okunamayan"], ONBELLEK["hata"]


@UYGULAMA.route("/api/sayfa")
def sayfa():
    ad = request.args.get("ad", "genel")
    if ad not in sunum.SAYFALAR:  # girdi yanıta yansıtılmaz
        return jsonify({"hata": "bilinmeyen sayfa"}), 400
    tablolar, params, okunamayan, hata = _veri()
    if hata:
        return jsonify({"hata": hata}), 503
    secim = {k: request.args.get(k) for k in sunum.SECIMLER if request.args.get(k)}
    return jsonify(sunum.sayfa(ad, tablolar, params, secim, okunamayan))


@UYGULAMA.route("/api/yenile")
def yenile():
    """Önbelleği boşaltır (gecelik çalışmadan hemen sonra görmek için)."""
    with ONBELLEK_KILIDI:
        ONBELLEK["zaman"] = 0.0
    return jsonify({"durum": "yenilendi"})
