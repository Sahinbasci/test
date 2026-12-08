"""İki takım sonuç tablosu (yuva a ve b): yarıda kalan yazım son geçerli sonucu bozmaz.

Gecenin sonuc_ ve model_ tabloları boştaki takıma yazılır (son başarılı gecenin takımı
olmayan); hepsi yazıldıktan sonra çalışma kaydının özet satırına takımın adı (yuva) ve
BASARILI yazılır: tek yayın işareti budur. Okuyanlar (ekran, dönem sonu) son başarılı gecenin
takımını okur. Yazım ortada kesilirse (hata, bellek yetmezliği, süreç ölümü) son başarılı
gecenin takımına hiç dokunulmamıştır; ekran eski tam veriyi gösterir. Gözlem, olay, dönem ve
kayıt tabloları tek takımdır: yalnız eklenirler ve kayıptan butunluk.py korur.
Veri kümesinin adı mantıksal ad + "_a" ya da "_b"dir (ör. sonuc_k1_a); kod mantıksal adla
çalışır, adı yalnız bu modül çevirir.
"""
from hat import gecmis

YUVALAR = ("a", "b")
ETIKETLI = ("sonuc_", "model_")


def etiketli_mi(ad):
    return ad.startswith(ETIKETLI)


def fiziksel(ad, yuva):
    """Veri kümesinin adı: sonuc_k1 → sonuc_k1_a."""
    if yuva not in YUVALAR:
        raise ValueError("bilinmeyen yuva: {}".format(yuva))
    return "{}_{}".format(ad, yuva)


def aktif(kayit):
    """Son başarılı gecenin takımı; başarılı gece yoksa ya da takımı yazılmamışsa None."""
    son = gecmis.son_basarili_gece(kayit)
    yuva = None if son is None else son.get("yuva")
    return yuva if yuva in YUVALAR else None


def bos(kayit):
    """Bu gecenin yazacağı takım: son başarılı gecenin takımı olmayan."""
    return "b" if aktif(kayit) == "a" else "a"


def oku(ortam, ad, kayit=None):
    """Mantıksal adla okuma: sonuc_ ve model_ tablosu son başarılı gecenin takımından (hiç
    başarılı gece yoksa None); öteki tablolar adıyla."""
    if not etiketli_mi(ad):
        return ortam.tablo_oku(ad)
    yuva = aktif(ortam.tablo_oku("calisma_kaydi") if kayit is None else kayit)
    return None if yuva is None else ortam.tablo_oku(fiziksel(ad, yuva))


def hepsini_oku(okuyucu, adlar):
    """{mantıksal ad: tablo}; okuyucu(veri kümesi adı) bir tabloyu okur (arka uç kendi hata
    yakalayıcısını verir). Önce çalışma kaydı okunur, takım ondan seçilir."""
    kayit = okuyucu("calisma_kaydi")
    yuva = aktif(kayit)
    tablolar = {"calisma_kaydi": kayit}
    for ad in adlar:
        if ad == "calisma_kaydi":
            continue
        if etiketli_mi(ad):
            tablolar[ad] = None if yuva is None else okuyucu(fiziksel(ad, yuva))
        else:
            tablolar[ad] = okuyucu(ad)
    return tablolar
