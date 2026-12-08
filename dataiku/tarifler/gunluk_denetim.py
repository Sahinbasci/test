"""Günlük denetim: ayrı bir Dataiku senaryosunun "Python kodu çalıştır" adımına yapıştırılır.

Senaryo: AVUKAT_PERF_DENETIM · tetikleyici: her gün 09:00 · tek adım: bu kod · bildirim:
başarısız olursa e-posta. Gecelik senaryo hiç başlamazsa (tetikleyici kapalı, sunucu yeniden
başlatıldı, senaryo takılı kaldı) kendi başarısızlık bildirimi gelmez; bu adım son başarılı
gecelik çalışmanın yaşına bakar, kalite.gecikme_uyari_saat'i aşmışsa hata vererek senaryoyu
başarısız işaretler. Yalnız okur, hiçbir tabloya yazmaz; iş kuralı içermez (hat.calisma.gecikme).
Henüz başarılı gece yoksa (kurulum dönemi) hata vermez. Ayın 2'si ve sonrasında bu ay hiç dönem
sonu çalışması kaydı yoksa da hata verir (hat.calisma.donem_sonu_kacti).
"""
from hat import ayar, calisma, gecmis
from hat.dataiku_ortam import DataikuOrtam

ortam = DataikuOrtam()
kayit = ortam.tablo_oku("calisma_kaydi")
son = gecmis.son_basarili_gece(kayit)
if son is None:
    print("Günlük denetim: henüz başarılı gecelik çalışma yok.")
else:
    saat, eski = calisma.gecikme(son, ayar.yukle(ortam, "params"))
    print("Günlük denetim: son başarılı gecelik çalışma", son["calisma_kimligi"], "·", saat,
          "saat önce")
    if eski:
        raise RuntimeError("Son başarılı gecelik çalışma {} saat önce ({}); gecelik senaryo "
                           "çalışmamış ya da kalmış olabilir. Veri Durumu sayfasına ve "
                           "AVUKAT_PERF_GECELIK senaryosunun son çalışmasına bakın.".format(
                               saat, son["calisma_kimligi"]))
if calisma.donem_sonu_kacti(kayit):
    raise RuntimeError("Bu ay dönem sonu senaryosu (AVUKAT_PERF_DONEM_SONU) hiç çalışmadı; "
                       "tetikleyicisine bakın ve senaryoyu elle çalıştırın.")
