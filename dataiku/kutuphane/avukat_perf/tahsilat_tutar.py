"""Tahsilat puanının tutar bileşeni: grup tahsilat oranı ve avukatın beklenen tahsilatı.

Oranlar yalnız avukata yazılan tahsilattan hesaplanır (Σ yazılan tahsilat ÷ Σ payla tartılmış
rücu tutarı). Grup tablosu grubun bütün oranını gösterir; avukatın beklentisi aynı gruptaki
diğer avukatların oranından kurulur (referans). Rücu tutarı sıfır olan dosyanın tahsilatı
sahibinin gerçekleşenine girer, ölçüt oranının payına girmez (paydada karşılığı yoktur; girseydi
diğer avukatların beklentisini yükseltirdi). Bu dosyaların evrenden çıkarılması Hukuk kararıdır.
"""
import pandas as pd

from avukat_perf.referans import seyrek_mi, tahsilat_olcutu


def grup_tablosu(pay, hareket, grup):
    """Grup başına dosya sayısı, rücu toplamı, avukata yazılan ve yazılamayan tahsilat."""
    tablo = pay.groupby(grup).agg(dosya_sayisi=("pay", "sum"),
                                  rucu_toplami=("maruziyet", "sum"))
    yazilan = hareket["avukat_kodu"].notna()
    tablo["atfedilen"] = hareket[yazilan].groupby(grup)["tutar"].sum()
    tablo["atanamayan"] = hareket[~yazilan].groupby(grup)["tutar"].sum()
    tablo = tablo.fillna(0.0)
    # Ekranda gösterilen grup oranı; beklenti diğer avukatların oranından gelir
    # (referans). Net tahsilatı eksi olan grupta (ör. ters kayıt) oran 0 gösterilir.
    oran = (tablo["atfedilen"] / tablo["rucu_toplami"]).where(
        (tablo["rucu_toplami"] > 0) & (tablo["atfedilen"] > 0), 0.0)
    return tablo.assign(oran=oran).reset_index()


def tutar(pay, hareket, grup, kirilim, en_az):
    """(grup tablosu, avukat × branş başına n, maruziyet, gerceklesen, beklenen).

    kirilim: grup sütunları ve brans. Beklenen = Σ diğer avukatların grup oranı × payla
    tartılmış rücu tutarı. n_olcutlu: diğerlerinin orana giren (rücu tutarı > 0) olgun dosyası en
    az en_az olan ölçütle karşılaştırılan olgun dosya (yeterli veri sayımı; bkz. referans);
    beklenen_seyrek, gerceklesen_seyrek: seyrek ölçütlü hücrelerden gelen kısım.
    hareket: kirilim ve rucu_tutari sütunlarıyla.
    """
    gruplar = grup_tablosu(pay, hareket, grup)
    anahtar = ["avukat_kodu"] + kirilim
    pay = pay.assign(n_oran=pay["pay"].where(pay["maruziyet"] > 0, 0.0))  # orana giren dosya
    tablo = pd.concat([
        pay.groupby(anahtar).agg(n=("pay", "sum"), maruziyet=("maruziyet", "sum"),
                                 n_oran=("n_oran", "sum")),
        hareket.groupby(anahtar)["tutar"].sum().rename("gerceklesen"),
        hareket[hareket["rucu_tutari"] > 0].groupby(anahtar)["tutar"].sum().rename("referans")],
        axis=1).fillna(0.0)
    tablo = tablo.reset_index()
    # 0 ya da eksi oran ölçüt değildir (True); büyüklük diğerlerinin orana giren olgun dosyası
    oran, buyukluk = tahsilat_olcutu(tablo, grup, "referans", "maruziyet", True, "n_oran")
    tablo["beklenen"] = tablo["maruziyet"] * oran
    seyrek = seyrek_mi(buyukluk, en_az)
    tablo["n_olcutlu"] = tablo["n"].where(~seyrek, 0.0)
    tablo["beklenen_seyrek"] = tablo["beklenen"].where(seyrek, 0.0)
    tablo["gerceklesen_seyrek"] = tablo["gerceklesen"].where(seyrek, 0.0)
    return gruplar, tablo.groupby(["avukat_kodu", "brans"], as_index=False)[
        ["n", "maruziyet", "gerceklesen", "beklenen", "n_olcutlu", "beklenen_seyrek",
         "gerceklesen_seyrek"]].sum()
