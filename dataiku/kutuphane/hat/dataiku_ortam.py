"""Dataiku ortamı: hattın tabloları kalıcı depo (klasör; hat/kalici_depo.py) ve aynası
veri kümesi; ham arşiv, ayarlar ve kaynak dosyaları yönetilen klasör (S3/MinIO ya da dosya
sistemi); gizliler Dataiku kullanıcı gizlileri. Senaryo adımında, not defterinde ve web arka
ucunda çalışır; her yöntem aktarım kontrolünde denenir. Veri kümesi okuması şema türleriyledir
(infer_with_pandas=False): pandas tahmini "000123" gibi kimliklerin baştaki sıfırlarını siler.
Şeması boş (hiç yazılmamış) veri kümesi "ilk çalışma"dır; başka her okuma hatası yukarı
iletilir. Saat dilimli tarih UTC'ye çevrilip saat dilimi kaldırılır (Dataiku UTC sayar).
"""
import os

from hat import kalici_depo
from hat.ortam import json_oku
from hat.veri_kumeleri import (ARSIV_KLASORU, AYAR_KLASORU, CIKTI, DOSYA_KLASORU,
                               DURUM_KLASORU)


# Sırayla denenir: bool_as_str DSS 11'de vardır; int_as_float DSS 13'te geldi (11–12 tanımaz).
SECENEKLER = ({}, {"bool_as_str": True}, {"int_as_float": True},
              {"int_as_float": True, "bool_as_str": True})


def _sema_turleriyle(veri_kumesi, ad):
    tanimayan = False
    for secenek in SECENEKLER:
        try:
            return veri_kumesi.get_dataframe(infer_with_pandas=False, **secenek)
        except TypeError:  # sürüm parametreyi tanımıyor; tür tahminine düşülmez
            if not secenek:
                raise ValueError(ad + ": Dataiku API'si infer_with_pandas=False okumayı "
                                 "desteklemiyor (tahmin baştaki sıfırları silerdi); yükseltin")
            tanimayan = True  # yalnız bu seçenek atlanır
        except ValueError:  # boş değerli tamsayı ya da mantıksal sütun: bir sonraki seçenek
            continue
    ek = (" Bu sürüm int_as_float'u tanımıyor: boş değerli tamsayı sütununun türünü veri "
          "kümesinin şemasında (Settings > Schema) double ya da string yapın." if tanimayan else "")
    raise ValueError(ad + ": şema türleriyle okunamadı (boş değerli tamsayı ya da mantıksal "
                     "sütun olabilir); pandas tahminine düşülmez." + ek)


def _utc_saf(tablo):
    for sutun in tablo.columns:
        if getattr(tablo[sutun].dtype, "tz", None) is not None:
            tablo[sutun] = tablo[sutun].dt.tz_convert("UTC").dt.tz_localize(None)
    return tablo


class DataikuOrtam(object):
    """arsiv_klasoru: ham arşiv için Dataiku yönetilen klasörünün adı."""

    def __init__(self, arsiv_klasoru=ARSIV_KLASORU):
        import dataiku
        self._dataiku = dataiku
        self._klasor = dataiku.Folder(arsiv_klasoru)
        self._durum = dataiku.Folder(DURUM_KLASORU)

    def tablo_oku(self, ad):
        """Hattın tablosu kalıcı depodan (dosya yoksa hiç yazılmamış: None); başka tablo veri
        kümesinden (şeması boşsa None). Okuma hatası yukarı iletilir; gece durur."""
        if ad in CIKTI:
            return kalici_depo.oku(self._durum, ad)
        veri_kumesi = self._dataiku.Dataset(ad)
        if not veri_kumesi.read_schema(raise_if_empty=False):
            return None
        return _utc_saf(_sema_turleriyle(veri_kumesi, ad))

    def tablo_yaz(self, ad, tablo):
        def ayna():
            self._dataiku.Dataset(ad).write_with_schema(tablo)
        if ad in CIKTI:
            kalici_depo.yaz(self._durum, ad, tablo, ayna)
        else:
            ayna()

    def veri_kumesi_oku(self, ad):
        """Kaynak veri kümesi (yöntem "dataiku"); tarih dönüşümü kalite kapısında yapılır."""
        return _sema_turleriyle(self._dataiku.Dataset(ad), ad)

    def dosya_oku(self, yol):
        """Kaynak dosyasının içeriği (bayt); diske geçici kopya yazılmaz (veri birikmez)."""
        with self._dataiku.Folder(DOSYA_KLASORU).get_download_stream(yol) as akis:
            return akis.read()

    def gizli(self, ad):
        bilgi = self._dataiku.api_client().get_auth_info(with_secrets=True)
        for gizli in bilgi.get("secrets", []):
            if gizli.get("key") == ad:
                return gizli.get("value")
        if ad in os.environ:
            return os.environ[ad]
        raise KeyError("Dataiku kullanıcı gizlisi bulunamadı: " + ad)

    def arsiv_var(self, yol):
        return kalici_depo.var(self._klasor, yol)

    def arsiv_yaz(self, yol, bayt):
        self._klasor.upload_data("/" + yol.lstrip("/"), bayt)

    def arsiv_oku(self, yol):
        with self._klasor.get_download_stream("/" + yol.lstrip("/")) as akis:
            return akis.read()

    def ayar_oku(self, ad, klasor=AYAR_KLASORU):
        """Yönetilen klasördeki JSON ayar dosyası (ör. params.json); Windows'ta kaydedilmiş
        dosyanın baştaki BOM işareti sorun çıkarmaz."""
        with self._dataiku.Folder(klasor).get_download_stream(ad) as akis:
            return json_oku(akis.read().decode("utf-8-sig"), ad)

    def ayar_oku_varsa(self, ad, klasor=AYAR_KLASORU):
        """Ek ayar dosyası (ör. params_ek.json) klasörde varsa içeriği, yoksa None."""
        yollar = self._dataiku.Folder(klasor).list_paths_in_partition()
        if "/" + ad not in set("/" + y.lstrip("/") for y in yollar):
            return None
        return self.ayar_oku(ad, klasor)
