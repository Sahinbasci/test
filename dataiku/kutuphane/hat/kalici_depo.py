"""Kalıcı depo: hattın yazdığı tabloların asıl kopyası kalici_depo yönetilen klasöründedir.

Her tablo tek dosyadır (tablolar/<ad>.jsonl.gz; türleri içindedir, hat/arsiv.paket). Dataiku'da
tablo önce buraya, sonra görünürlük için aynı adlı veri kümesine (ayna) yazılır; okuma
depodandır. Neden:
- Bundle Automation node'a veri kümesinin şemasını taşır, verisini taşımaz; her yayında şema
  Designer'ınkiyle değişir. Şemaya bakan okuyucu geçmişi "ilk çalışma" sanıp silebilirdi.
  Klasör içeriği bundle'a eklenmez, yayından etkilenmez.
- Veri kümesine yazım önce siler, sonra yazar (S3); arada kesilen gece geçmişi kaybettirirdi.
  Dosya tek nesne olarak yazılır: bütün ya da hiç.
Dosya yoksa tablo hiç yazılmamıştır (yeni kurulum; veri kümesine bakılmaz, Automation'da
yayınla gelen şema yanıltmaz). Depo silinirse ham arşivdeki başarılı gece işareti bunu yakalar
(hat/butunluk.py). Ayna yazılamazsa uyarı verilir, gece sürer: hesap ve ekran depodan okur.
Klasörün içeriği bundle'a asla eklenmez: etkinleştirme canlı geçmişin yerine geçerdi.
"""
from hat import arsiv

KOK = "/tablolar/"


def yol(ad):
    return KOK + ad + "." + arsiv.BICIM


def var(klasor, yol_):
    """Yalnız bu yol sorulur (get_path_details): S3'te büyüyen klasörün tamamını listelemek
    yavaştır. Yöntem yoksa, hata verirse ya da yanıtında "exists" yoksa listelenir."""
    tam = "/" + yol_.lstrip("/")
    try:
        bilgi = klasor.get_path_details(tam)
    except Exception:  # eski sürüm ya da olmayan yolda hata veren sürüm
        bilgi = None
    if isinstance(bilgi, dict) and "exists" in bilgi:
        return bool(bilgi["exists"])
    yollar = klasor.list_paths_in_partition()
    return tam in set("/" + y.lstrip("/") for y in yollar)


def oku(klasor, ad):
    """Depodaki tablo; dosya yoksa None."""
    if not var(klasor, yol(ad)):
        return None
    with klasor.get_download_stream(yol(ad)) as akis:
        return arsiv.paketten(akis.read())


def yaz(klasor, ad, tablo, ayna):
    """Önce depo (asıl), sonra ayna (veri kümesi; ayna() yazar)."""
    klasor.upload_data(yol(ad), arsiv.paket(tablo))
    try:
        ayna()
    except Exception as hata:  # Flow görünürlüğü; hesap ve ekran depodan okur
        print("UYARI · {} veri kümesine yazılamadı ({}: {}); kalıcı depo güncel.".format(
            ad, type(hata).__name__, str(hata)[:200]))
