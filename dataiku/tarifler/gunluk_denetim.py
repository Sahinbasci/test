"""Günlük denetim: ayrı bir Dataiku senaryosunun "Python kodu çalıştır" adımına yapıştırılır.

Senaryo: AVUKAT_PERF_DENETIM · tetikleyici: her gün 09:00 (Europe/Istanbul) · tek adım: bu kod ·
bildirim: başarısız olursa. Gecelik senaryo hiç başlamazsa (tetikleyici kapalı, sunucu yeniden
başlatıldı, senaryo takılı kaldı) kendi başarısızlık bildirimi gelmez; bu adım son başarılı
gecelik çalışmanın yaşına bakar, kalite.gecikme_uyari_saat'i aşmışsa hata vererek senaryoyu
başarısız işaretler. Yalnız okur, hiçbir tabloya yazmaz; iş kuralı içermez (hat.calisma.gecikme).
Henüz başarılı gece yoksa (kurulum dönemi) hata vermez. Ayın 2'si ve sonrasında, sistemin canlı
olduğu önceki ay hâlâ yayımlanmamışsa da hata verir (hat.donem_secimi.donem_sonu_kacti).
"""
from hat import ayar, calisma, donem_secimi, gecmis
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
if donem_secimi.donem_sonu_kacti(kayit, ortam.tablo_oku("puan_donem")):
    raise RuntimeError("Geçen ay henüz yayımlanmadı. AVUKAT_PERF_GECELIK senaryosunun son "
                       "çalışmalarına (2. adım, dönem sonu) ve calisma_kaydi'ndaki DONEM_SONU "
                       "satırlarına bakın; sorun giderilince senaryo elle çalıştırılır.")
