"""MinIO (S3) bağlantı provası: kurulumdan önce, bağlantının işe yarayıp yaramadığını görmek için.

Projede yeni bir Python not defterinin bir hücresine yapıştırıp çalıştırın. Kütüphane gerekmez
(2. adımdan önce de çalışır). BAGLANTI'ya MinIO'yu gösteren Dataiku S3 bağlantısının adını yazın.
Geçici bir veri kümesi (minio_provasi_tablo) ve geçici bir yönetilen klasör
(minio_provasi_klasor) oluşturur; yazar, üzerine yazar, okur, listeler ve süreyi ölçer; sonunda
ikisini de siler. Gerçek veri kullanmaz. Her satır TAMAM ya da SORUN der; SORUN satırındaki
ileti satır verisi içermez, Dataiku yöneticisiyle paylaşılabilir.
"""
import time

import dataiku
import pandas as pd

BAGLANTI = ""  # MinIO'yu gösteren S3 bağlantısının adı (Dataiku yöneticisinden)
KLASOR_TURU = "S3"
BICIM = None  # veri kümesi biçimi; boşsa bağlantının varsayılanı (yönetici isterse "CSV_UNIX_GZIP")
TABLO, KLASOR = "minio_provasi_tablo", "minio_provasi_klasor"

proje = dataiku.api_client().get_default_project()
deneme = pd.DataFrame({"kimlik": ["000123", "D-001"], "tutar": [1234.56, None],
                       "tarih": pd.to_datetime(["2026-11-19 00:00:00", "2026-11-19 23:30:00"]),
                       "mantiksal": [True, False]})


def adim(ad, is_):
    baslangic = time.time()
    try:
        sonuc = is_()
    except Exception as hata:  # ileti olduğu gibi yazılır: yetki, bağlantı, sürüm
        print("SORUN ·", ad, "·", type(hata).__name__, "·", str(hata)[:300])
        return False
    ek = "" if sonuc is None else " · " + str(sonuc)
    print("TAMAM · {} · {:.1f} sn{}".format(ad, time.time() - baslangic, ek))
    return True


def onceki_provayi_temizle():
    """Yarıda kalmış bir provanın geçicileri varsa siler (aynı adla yeniden oluşturulabilsin)."""
    silinen = []
    if TABLO in [oge["name"] for oge in proje.list_datasets()]:
        proje.get_dataset(TABLO).delete(drop_data=True)
        silinen.append(TABLO)
    for oge in proje.list_managed_folders():
        if oge.get("name") == KLASOR:
            dataiku.Folder(oge["id"]).delete_path("/deneme")
            proje.get_managed_folder(oge["id"]).delete()
            silinen.append(KLASOR)
    return "silinen: " + (", ".join(silinen) or "yok")


def tablo_olustur():
    try:
        yardimci = proje.new_managed_dataset(TABLO)
    except AttributeError:  # çok eski sürüm
        yardimci = proje.new_managed_dataset_creation_helper(TABLO)
    if BICIM:  # Parquet, Hadoop entegrasyonu olmayan sunucuda yazılamaz; CSV seçilir
        yardimci.with_store_into(BAGLANTI, format_option_id=BICIM)
    else:
        yardimci.with_store_into(BAGLANTI)
    yardimci.create()
    ham = proje.get_dataset(TABLO).get_settings().get_raw()
    return "tür {} · bağlantı {}".format(ham.get("type"), ham.get("params", {}).get("connection"))


def tablo_oku():
    geri = dataiku.Dataset(TABLO).get_dataframe(infer_with_pandas=False)
    if list(geri["kimlik"]) != ["000123", "D-001"]:
        raise ValueError("kimliğin baştaki sıfırı korunmadı")
    return "türler " + ", ".join("{}={}".format(s, t) for s, t in geri.dtypes.items())


klasor = {}


def klasor_olustur():
    klasor["nesne"] = proje.create_managed_folder(KLASOR, folder_type=KLASOR_TURU,
                                                  connection_name=BAGLANTI)
    klasor["kimlik"] = klasor["nesne"].id
    return "kimlik " + klasor["kimlik"]


def klasor_dene():
    hedef = dataiku.Folder(klasor["kimlik"])
    hedef.upload_data("/deneme/a.txt", "deneme".encode("utf-8"))
    bulundu = "/deneme/a.txt" in ["/" + yol.lstrip("/") for yol in hedef.list_paths_in_partition()]
    with hedef.get_download_stream("/deneme/a.txt") as akis:
        ayni = akis.read() == "deneme".encode("utf-8")
    if not (bulundu and ayni):
        raise ValueError("dosya listede yok ya da geri okunan farklı")
    return "yazıldı, listelendi, geri okundu"


if not BAGLANTI:
    raise ValueError("BAGLANTI boş: S3 bağlantısının adını yazın")
adim("önceki provadan kalanları temizleme", onceki_provayi_temizle)
adim("veri kümesi oluşturma", tablo_olustur)
adim("ilk yazım", lambda: dataiku.Dataset(TABLO).write_with_schema(deneme))
adim("okuma (şema türleriyle)", tablo_oku)
adim("üzerine yazma (kovada silme yetkisi)",
     lambda: dataiku.Dataset(TABLO).write_with_schema(deneme.iloc[0:1]))
adim("0 satırlık yazım", lambda: dataiku.Dataset(TABLO).write_with_schema(deneme.iloc[0:0]))
if adim("klasör oluşturma", klasor_olustur):
    adim("klasöre yazma, listeleme, okuma", klasor_dene)
    adim("klasör dosyasını silme", lambda: dataiku.Folder(klasor["kimlik"]).delete_path("/deneme"))
    adim("geçici klasörü kaldırma", lambda: klasor["nesne"].delete())
adim("geçici veri kümesini verisiyle kaldırma",
     lambda: proje.get_dataset(TABLO).delete(drop_data=True))
print("Bitti. Bütün satırlar TAMAM ise 3. adımda BAGLANTI ve KLASOR_BAGLANTISI bu ad olur.")
