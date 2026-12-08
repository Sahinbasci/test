"""Branş bazında gerçekleşen / beklenen tahsilat oranının dağılımı (nokta şeridi verisi).

Avukat × branş kırılımından (sonuc_tahsilat_brans) yalnız o branşta yeterli veri eşiğine
ulaşan (yeterli; kural hesap anında yazılır) ve oranı olan satırlar sayılır: az dosyalı
satırın oranı şansa çok bağlıdır. Oran 1 beklenen düzeydir. Satır türleri (tur):
- OZET: branş başına sayılan avukat (adet), çeyrekler (ceyrek_alt, ortanca, ceyrek_ust; doğrusal
  ara değer), en düşük ve en yüksek oran, eşiğe ulaşmadığı ya da oranı olmadığı (beklenen yok)
  için sayılmayan avukat (disarida). Hiç sayılan avukatı olmayan branşın değerleri boştur.
- NOKTA: sayılan her avukat (avukat_kodu, oran); branş içinde orana göre artan.
Branşlar sayılan avukat sayısına göre çoktan aza, eşitlikte ada göre sıralanır.
"""
import pandas as pd

from avukat_perf.mantik import dogru_seri

SUTUNLAR = ["tur", "brans", "adet", "ceyrek_alt", "ortanca", "ceyrek_ust", "en_dusuk",
            "en_yuksek", "disarida", "avukat_kodu", "oran"]


def _ozet(ad, oranlar, disarida):
    if oranlar.empty:
        return {"tur": "OZET", "brans": ad, "adet": 0, "disarida": disarida}
    q1, ortanca, q3 = (float(oranlar.quantile(oran)) for oran in (0.25, 0.5, 0.75))
    return {"tur": "OZET", "brans": ad, "adet": len(oranlar), "ceyrek_alt": q1,
            "ortanca": ortanca, "ceyrek_ust": q3, "en_dusuk": float(oranlar.min()),
            "en_yuksek": float(oranlar.max()), "disarida": disarida}


def oran_dagilimi(brans):
    """Branş başına özet ve nokta satırları; tablo yoksa ya da eski biçimdeyse None."""
    if brans is None or brans.empty or "yeterli" not in brans.columns:
        return None
    sayilan = dogru_seri(brans["yeterli"]) & brans["oran"].notna()
    adet = sayilan.groupby(brans["brans"]).sum()
    sira = sorted(adet.index, key=lambda ad: (-adet[ad], str(ad)))
    satirlar = []
    for ad in sira:
        bu = brans["brans"] == ad
        oranlar = brans.loc[bu & sayilan, "oran"].astype(float)
        satirlar.append(_ozet(ad, oranlar, int((bu & ~sayilan).sum())))
        satirlar += [{"tur": "NOKTA", "brans": ad, "avukat_kodu": brans.at[i, "avukat_kodu"],
                      "oran": float(deger)} for i, deger in oranlar.sort_values().items()]
    return pd.DataFrame(satirlar, columns=SUTUNLAR)
