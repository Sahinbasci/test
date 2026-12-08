"""Tahsilat bileşenlerinin sunumu: avukat kartındaki branş tablosu, aylık tahsilat tablosu ve
Genel Bakış'taki branşa göre tahsilat sıralaması."""
import pandas as pd

from avukat_perf.mantik import dogru_mu
from avukat_perf.ortak import yuvarla
from avukat_perf.params_sema import GORUNUM
from avukat_perf.portfoy import ATANAMAYAN
from arayuz.temel import kayitlar, secili

AYLIK_TABLO_AY = 12  # tabloda gösterilen son ay sayısı (sütun)


def brans_tablosu(tablolar, kod):
    """Avukatın branş satırları (olgun dosya sayısına göre azalan) ve bütün dosyaları için
    toplam satırı (toplam=True; avukatın tahsilat sonucundan)."""
    brans = secili(tablolar.get("sonuc_tahsilat_brans"), "avukat_kodu", kod)
    if brans is None or brans.empty:
        return []
    parcalar = [brans.sort_values(["n", "brans"], ascending=[False, True]).assign(toplam=False)]
    genel = secili(tablolar.get("sonuc_tahsilat_avukat"), "avukat_kodu", kod)
    if genel is not None and not genel.empty:
        parcalar.append(genel.assign(brans=None, toplam=True))
    return kayitlar("avukat.brans", pd.concat(parcalar, ignore_index=True, sort=False))


def brans_sirasi(tablolar, params):
    """Branş başına avukatların branş tahsilat puanı sırası. sira yalnız puanı olan satırlar
    arasında, ekrandaki gibi yuvarlanmış puana göre; eşit puan aynı sırayı alır (1, 2, 2, 4),
    genel sıradaki gibi. Puanı olmayan satır (eksik_nedeni) branşın sonunda, sırasız. Branşlar
    ekran adları listesindeki sırayla (gorunum.brans_adlari); listede olmayan koduyla sonda."""
    brans = tablolar.get("sonuc_tahsilat_brans")
    if brans is None or brans.empty:
        return []
    avukat = tablolar.get("model_avukat")
    unvan = {} if avukat is None else dict(zip(avukat["avukat_kodu"], avukat["unvan"]))
    adlar = (params.get(GORUNUM) or {}).get("brans_adlari") or []
    yer = {oge[0]: no for no, oge in enumerate(adlar) if len(oge) == 2}
    puan = brans["puan"].map(yuvarla)
    tablo = brans.assign(
        puan=puan, unvan=brans["avukat_kodu"].map(unvan),
        sira=puan.groupby(brans["brans"]).rank(method="min", ascending=False),
        _b=brans["brans"].map(lambda ad: yer.get(ad, len(yer))), _ad=brans["brans"].astype(str),
        _yok=puan.isna(), _p=-puan.fillna(0.0))
    return kayitlar("genel.brans_sirasi", tablo.sort_values(
        ["_b", "_ad", "_yok", "_p", "avukat_kodu"], kind="mergesort"))


def aylik_tablo(aylik):
    """Avukat × ay tahsilatı: hesap anındaki ay ızgarasının son AYLIK_TABLO_AY ayı, tahsilatsız ay
    sıfır. toplam: avukatın bu aylardaki toplamı (sıralama için); avukata yazılamayan en sonda."""
    if aylik is None or aylik.empty:
        return []
    ilk, son = aylik["ilk_ay"].iloc[0], aylik["son_ay"].iloc[0]
    aylar = [str(ay) for ay in pd.period_range(ilk, son, freq="M")][-AYLIK_TABLO_AY:]
    kismi = son if dogru_mu(aylik["son_ay_kismi"].iloc[0]) else None
    tutar = aylik[aylik["ay"].isin(aylar)].groupby(["avukat_kodu", "ay"])["tutar"].sum()
    izgara = pd.MultiIndex.from_product([sorted(aylik["avukat_kodu"].unique()), aylar],
                                        names=["avukat_kodu", "ay"])
    tablo = tutar.reindex(izgara, fill_value=0.0).reset_index()
    tablo["toplam"] = tablo.groupby("avukat_kodu")["tutar"].transform("sum")
    sira = tablo["toplam"].where(tablo["avukat_kodu"] != ATANAMAYAN, -float("inf"))
    tablo = tablo.assign(kismi=tablo["ay"] == kismi, _s=sira)
    return kayitlar("genel.aylik_avukat", tablo.sort_values(
        ["_s", "avukat_kodu", "ay"], ascending=[False, True, True]))
