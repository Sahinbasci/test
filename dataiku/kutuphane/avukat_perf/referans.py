"""Beklentinin karşılaştırma ölçütü: aynı gruptaki DİĞER avukatların oranı (tahsilat ve süre).

Avukatın kendi sonucu kendi beklentisine girmez. Böylece fazla başarı kendi ölçütünü
yükseltmez ve grupta payı büyük olan avukatın sapması bastırılmaz; herkes aynı başarıdaysa yine
herkes 75 alır. Grupta başka avukat yoksa sıradaki katman (daha geniş grup), en son bütün diğer
avukatlar kullanılır. Katman seçimi tek yerdedir:
- Tahsilat: dosya grubu, branş, bütün diğerleri. Tutar bileşeninde diğerlerinin oranı 0 ya da
  eksiyse (kimse tahsil etmedi, ters kayıt) ölçüt yok sayılır, üst katmana geçilir; hepsinde
  yoksa oran 0 (beklenen sıfır, puan yok). Net tahsilatı yarım kuruşu aşmayan ölçüt de yok
  sayılır: ters kayıtla sıfırlanan toplamın kayan nokta artığı (1e-12) ölçüt olmaz. Sıklık
  ve güncellikte 0 geçerli bir ölçüttür (o yaş bandında kimseden tahsilat beklenmez; beklenen
  0 puanı gizlemez).
- Süre: kriter × süreç × branş, kriter × süreç, bütün diğerleri. Diğerlerinin düşüm oranı 0
  geçerli bir ölçüttür (kimse gecikmedi). Başka avukat yoksa ölçüt yoktur, 0 sayılmaz.
Ölçütün büyüklüğü (kullanılan katmandaki diğer avukatların dosya ya da dönem sayısı) ayrıca
döner. Seyrek ölçüt katmanı değiştirmez (üst katman farklı oranlı olabilir, grupta baskın
avukatı yanlı karşılaştırırdı); eşiğin altındaki ölçütle karşılaştırılan dosyalar yeterli veri
sayımına girmez, puan 'Yeterli veri yok' uyarısıyla gösterilir.
"""
import pandas as pd

from avukat_perf.tahsilat_puan import YARIM_KURUS

AVUKAT = "avukat_kodu"


def _oran(tablo, anahtar, pay, payda, sifir_olcut_degil, sayi):
    """(diğerlerinin oranı, diğerlerinin sayi toplamı) bu katmanda."""
    sutunlar = [pay, payda] + [ad for ad in (sayi,) if ad not in (pay, payda)]
    toplam = tablo.groupby(anahtar)[sutunlar].transform("sum")
    kendi = tablo.groupby([AVUKAT] + anahtar)[sutunlar].transform("sum")
    diger = toplam - kendi
    diger_pay, diger_payda = diger[pay], diger[payda]
    oran = (diger_pay / diger_payda).where(diger_payda > 0)
    oran = oran.where(diger_pay > YARIM_KURUS) if sifir_olcut_degil else oran
    return oran, diger[sayi]


def olcut(tablo, katmanlar, pay, payda, sifir_olcut_degil, sayi=None):
    """Satır başına (diğer avukatların pay ÷ payda oranı, ölçütün büyüklüğü); ilk ölçütü olan
    katmandan. Ölçüt yoksa ikisi de boş.

    tablo: avukat_kodu, katman sütunları, pay, payda ve sayi. katmanlar: daralandan genişleyene
    anahtar listeleri; sonuncusundan sonra bütün diğer avukatlar denenir. sayi: büyüklüğün
    sütunu (verilmezse payda).
    """
    sayi = sayi or payda
    tablo = tablo.assign(_tum=0)
    oran = pd.Series(float("nan"), index=tablo.index)
    buyukluk = oran.copy()
    for anahtar in [list(katman) for katman in katmanlar] + [["_tum"]]:
        yeni, boyut = _oran(tablo, anahtar, pay, payda, sifir_olcut_degil, sayi)
        buyukluk = buyukluk.where(oran.notna() | yeni.isna(), boyut)
        oran = oran.fillna(yeni)
    return oran, buyukluk


def seyrek_mi(buyukluk, en_az):
    """Ölçüt eşiğin altında mı (ölçüt yoksa da). Büyüklük kesirli olabilir: 9,999… 10 sayılır."""
    return ~(buyukluk.round(9) >= en_az)


def tahsilat_olcutu(tablo, grup, pay, payda, sifir_olcut_degil, sayi=None):
    """Tahsilat katmanları: dosya grubu, branş, bütün diğerleri. Ölçüt yoksa oran 0."""
    oran, buyukluk = olcut(tablo, [grup, ["brans"]], pay, payda, sifir_olcut_degil, sayi)
    return oran.fillna(0.0), buyukluk
