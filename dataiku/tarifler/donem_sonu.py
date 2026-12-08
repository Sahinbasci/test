"""Dönem sonu: Dataiku senaryosunun "Python kodu çalıştır" adımına yapıştırılır.

Senaryo: AVUKAT_PERF_DONEM_SONU · tetikleyici: her ayın 1'i 06:00 (gecelik çalışmadan sonra).
Bir önceki takvim ayını yayımlar (hat.donem_akisi.calistir): dönem kesitinde sütun puanları
→ sonuç kontrolleri → sürümlü yayın (puan_donem, birlesik_donem). Yayımlanmış dönem
değiştirilmez; içerik ya da kurallar değiştiyse yeni sürüm eklenir.

Belirli bir dönemi yeniden hesaplatmak (düzeltme) için senaryo elle çalıştırılmadan önce proje
değişkenlerine {"donem": "2026-10", "donem_gunu": "<bugün YYYY-AA-GG>"} yazılır; iş bitince
silinir. Değişken yalnız o gün geçerlidir; unutulsa da ertesi gün yok sayılır ve yeni ay yine
yayımlanır (hat.donem_degiskeni, hat.donem_akisi.yayimlanacak_donemler).
Ay sonunu kapsayan başarılı bir gecelik çalışma yoksa yayın yapılmaz ve adım hata verir.
Yayımlanmayan her dönem (kontrol geçmedi, model tablosu kesik, kaynak bekleniyor ya da hesap
hatası) calisma_kaydi'nda DONEM_SONU satırıyla görülür; kaynak bekleniyor dışındakilerin nedeni
kalite_sonucu'nda da aynı kimlikle yazılır. Gecelik senaryo o an çalışıyorsa adım hiçbir şey
yazmadan durur (hat.tek_yazici); gecelik bitince elle yeniden çalıştırılır.
"""
import dataiku

from hat import ayar, calisma, donem_akisi, donem_degiskeni, tek_yazici
from hat.dataiku_ortam import DataikuOrtam

tek_yazici.denetle(dataiku.api_client().get_default_project(), tek_yazici.DONEM_SONU)
ortam = DataikuOrtam()
params = ayar.yukle(ortam, "params")
degisken, uyari = donem_degiskeni.secilen_donem(dataiku.get_custom_variables(), calisma.simdi())
if uyari:
    print("Not:", uyari)
donemler = donem_akisi.yayimlanacak_donemler(degisken, calisma.simdi(),
                                             ortam.tablo_oku("puan_donem"))
hatalar = []
for donem_adi in donemler:
    ozet = donem_akisi.calistir(ortam, params, donem_adi)
    print("Dönem sonu:", donem_adi, ozet)
    if ozet["karar"] != "GECTI":
        hatalar.append("{} {} (çalışma {})".format(donem_adi, ozet["karar"],
                                                    ozet["calisma_kimligi"]))
if degisken:
    print("Not: 'donem' proje değişkeni tanımlı ({}); düzeltme bittiyse silin.".format(degisken))
if hatalar:
    raise RuntimeError("Yayımlanmayan dönem: " + "; ".join(hatalar)
                    + ". Ayrıntı calisma_kaydi (DONEM_SONU) ve kalite_sonucu veri kümelerinde, "
                    "aynı çalışma kimliğiyle.")
