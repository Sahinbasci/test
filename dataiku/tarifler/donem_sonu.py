"""Dönem sonu: AVUKAT_PERF_GECELIK senaryosunun 2. adımına ("Python kodu çalıştır") yapıştırılır.

Her gece 1. adımdan (gecelik_calisma.py) sonra çalışır; 1. adım hata verirse çalışmaz (adımın
varsayılan koşulu "If no prior step failed"). İki adım aynı senaryoda olduğu için hiçbir zaman
aynı anda çalışmaz. Hangi dönemin yayımlanacağına hat.donem_secimi karar verir: önceki ay
yayımlanmamışsa, sistem o ay canlıysa ve ay sonunu kapsayan başarılı gece varsa yayımlanır. Çoğu
gece yapılacak iş yoktur, adım hiçbir şey yazmaz; ayın 1'i gecesi kalırsa ay, sonraki başarılı
gecede yayımlanır. Yayın (hat.donem_akisi.calistir): dönem kesitinde sütun puanları → sonuç
kontrolleri → sürümlü yayın (puan_donem, birlesik_donem). Yayımlanmış dönem değiştirilmez; içerik
ya da kurallar değiştiyse yeni sürüm eklenir.

Belirli bir dönemi yeniden hesaplatmak (düzeltme) için proje değişkenlerine {"donem": "2026-10",
"donem_gunu": "<bugün YYYY-AA-GG>"} yazılır ve AVUKAT_PERF_GECELIK elle çalıştırılır (bugünün
gecesi başarılıysa 1. adım kaynak okumaz); iş bitince değişken silinir. Değişken yalnız o gün
geçerlidir; unutulsa da ertesi gün yok sayılır (hat.donem_degiskeni).
Yayımlanmayan dönem (kontrol geçmedi, model tablosu kesik, kaynak bekleniyor ya da hesap hatası)
calisma_kaydi'nda DONEM_SONU satırıyla görülür; nedeni kalite_sonucu'nda aynı kimlikle yazılır ve
adım hata verir.
"""
import dataiku

from hat import ayar, calisma, donem_akisi, donem_degiskeni, donem_secimi
from hat.dataiku_ortam import DataikuOrtam

ortam = DataikuOrtam()
params = ayar.yukle(ortam, "params")
degisken, uyari = donem_degiskeni.secilen_donem(dataiku.get_custom_variables(), calisma.simdi())
if uyari:
    print("Not:", uyari)
donemler, notlar = donem_secimi.yayimlanacak_donemler(
    degisken, calisma.simdi(), ortam.tablo_oku("calisma_kaydi"), ortam.tablo_oku("puan_donem"))
for metin in notlar:
    print("Not:", metin)
if not donemler:
    print("Dönem sonu: yayımlanacak dönem yok.")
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
