"""Ham arşiv: her kaynağın gelen verisi, değiştirilmeden, kaynak ve çekim gününe göre yazılır.

Yol: ham/kaynak=<ad>/cekim_tarihi=<YYYY-AA-GG>/calisma=<kimlik>/veri.jsonl.gz, yanında
bilgi.json (satır sayısı, sütunlar ve türleri, biçim, yöntem, normalleştirme ayarları). Her satır
bir JSON listesidir; kalite kapısının ayırdığı türler korunur: metin, sayı, mantıksal değer, boş
değer ("000123" ile 123, "1.234" ile 1.234, boş metin ile boş değer ayrılır; NaN ve pd.NA boş
değer olur). Tarih ve saat {"$zaman": ISO}, liste ve sözlük (API'nin iç içe alanları)
{"$json": ...} olur; başka nesne {"$metin": str} olarak saklanır. Sonsuz sayı JSON'un standart
dışı Infinity yazımıyla saklanır (Python okur); oku tabloya geri çevirir. Var olan dosyanın
üzerine yazılmaz (ikinci çalışma yeni kimlikle yazar). Manifest calisma/ altındadır (manifest.py).
paket/paketten aynı biçimi türleri dosyanın içinde taşıyarak kalıcı depoya uygular."""
import datetime
import gzip
import json
import math

import pandas as pd


BICIM = "jsonl.gz"


def yol(kaynak, cekim_tarihi, calisma_kimligi, dosya_adi):
    return "ham/kaynak={}/cekim_tarihi={}/calisma={}/{}".format(
        kaynak, cekim_tarihi, calisma_kimligi, dosya_adi)


def _hucre(deger):
    if deger is None or deger is pd.NaT:
        return None
    if pd.api.types.is_bool(deger):
        return bool(deger)
    if pd.api.types.is_integer(deger):
        return int(deger)
    if pd.api.types.is_float(deger):
        return None if math.isnan(deger) else float(deger)
    if isinstance(deger, str):
        return deger
    if isinstance(deger, (datetime.date, datetime.datetime)):  # pd.Timestamp da datetime'dır
        return {"$zaman": deger.isoformat()}
    if type(deger).__name__ == "datetime64":
        return None if pd.isna(deger) else {"$zaman": pd.Timestamp(deger).isoformat()}
    if isinstance(deger, (list, tuple, dict)):
        return {"$json": json.loads(json.dumps(deger, ensure_ascii=False, default=str))}
    try:
        if pd.isna(deger):
            return None
    except (TypeError, ValueError):  # dizi benzeri: metin olarak saklanır
        pass
    return {"$metin": str(deger)}


def _geri(deger):
    if not isinstance(deger, dict):
        return deger
    if "$json" in deger:
        return deger["$json"]
    if "$metin" in deger:
        return deger["$metin"]
    try:
        return pd.Timestamp(deger["$zaman"])
    except (ValueError, OverflowError):  # pandas aralığı dışı tarih (ör. 0001-01-01): metin
        return deger["$zaman"]


def _bayt(tablo, bas=None):  # ilk satır: sütun adları (ham arşiv) ya da sütun ve türler (paket)
    bas = [str(sutun) for sutun in tablo.columns] if bas is None else bas
    satirlar = [json.dumps(bas, ensure_ascii=False)]
    satirlar += [json.dumps([_hucre(deger) for deger in satir], ensure_ascii=False)
                 for satir in tablo.itertuples(index=False, name=None)]
    return gzip.compress("\n".join(satirlar).encode("utf-8"))


def paket(tablo):
    """Kalıcı depo dosyası (hat/kalici_depo.py): türler dosyanın içindedir, tek nesne yazılır."""
    return _bayt(tablo, {"sutunlar": [str(s) for s in tablo.columns],
                         "turler": {str(s): str(t) for s, t in tablo.dtypes.items()}})


def paketten(bayt):
    satirlar = gzip.decompress(bayt).decode("utf-8").split("\n")
    bas = json.loads(satirlar[0])
    return _tablo(bas["sutunlar"], satirlar[1:], bas["turler"])


def oku(bayt, turler):
    """Arşiv dosyasından tablo; turler bilgi.json'daki sütun türleri ({sütun: dtype})."""
    satirlar = gzip.decompress(bayt).decode("utf-8").split("\n")
    return _tablo(json.loads(satirlar[0]), satirlar[1:], turler)


def _tablo(sutunlar, satirlar, turler):
    veri = [[_geri(deger) for deger in json.loads(satir)] for satir in satirlar]
    tablo = pd.DataFrame(veri, columns=sutunlar, dtype=object)
    for sutun in sutunlar:
        tur = turler.get(sutun, "object")
        if tur.startswith("datetime64"):
            dilim = tur[:-1].split(", ")[1] if ", " in tur else None  # datetime64[ns, UTC]
            tarih = pd.to_datetime(tablo[sutun], utc=dilim is not None)
            try:
                tablo[sutun] = tarih.dt.tz_convert(dilim) if dilim else tarih
            except Exception:  # adı çözülemeyen sabit ofset (pytz.FixedOffset): UTC kalır
                tablo[sutun] = tarih
        elif tur != "object":
            tablo[sutun] = tablo[sutun].astype(tur)
    return tablo


def yaz(ortam, kaynak, tablo, cekim_tarihi, calisma_kimligi, ek_bilgi):
    """Ham tabloyu arşive yazar, veri dosyasının yolunu döndürür."""
    veri_yolu = yol(kaynak, cekim_tarihi, calisma_kimligi, "veri." + BICIM)
    if ortam.arsiv_var(veri_yolu):
        raise ValueError("arşiv dosyası zaten var, üzerine yazılmaz: " + veri_yolu)
    ortam.arsiv_yaz(veri_yolu, _bayt(tablo))
    bilgi = dict(ek_bilgi, satir_sayisi=len(tablo), sutunlar=[str(s) for s in tablo.columns],
                 turler={str(s): str(t) for s, t in tablo.dtypes.items()}, bicim=BICIM)
    metin = json.dumps(bilgi, ensure_ascii=False, default=str, indent=2)
    ortam.arsiv_yaz(yol(kaynak, cekim_tarihi, calisma_kimligi, "bilgi.json"),
                    metin.encode("utf-8"))
    return veri_yolu
