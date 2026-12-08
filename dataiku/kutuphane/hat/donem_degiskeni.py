"""Dönem sonunun elle yeniden yayın değişkeni: tek kullanımlıktır.

Belirli bir dönemi yeniden yayımlatmak için senaryodan önce proje değişkenlerine
{"donem": "2026-10", "donem_gunu": "2026-12-03"} yazılır. Değişken yalnız donem_gunu (İstanbul
saatiyle bugün) geçerlidir; ertesi gün kendiliğinden yok sayılır. Böylece silinmesi unutulsa da
eski dönem her ay, her kod ya da kural değişiminde yeniden yayımlanıp düzeltme sürümü açmaz.
Biçimi bozuk değişken de yok sayılır; bir önceki ayın yayını engellenmez. Automation node'da
yerel değişken (Local variables) kullanılır: genel değişken bundle ile taşınır.
"""
import re

import pandas as pd


def secilen_donem(degiskenler, simdi):
    """(yeniden yayımlanacak dönem ya da None, uyarı metni ya da None)."""
    donem = (degiskenler or {}).get("donem")
    if not donem:
        return None, None
    if not re.match(r"^\d{4}-\d{2}$", str(donem)):
        return None, "'donem' değişkeni YYYY-AA biçiminde değil; yok sayıldı."
    bugun = pd.Timestamp(simdi).strftime("%Y-%m-%d")
    gun = degiskenler.get("donem_gunu")
    if gun != bugun:
        return None, ("'donem' değişkeni ({}) yalnız donem_gunu günü geçerlidir (donem_gunu: {}, "
                      "bugün: {}); yok sayıldı. Yeniden yayın için ikisini birlikte yazın, iş "
                      "bitince silin.".format(donem, gun, bugun))
    return str(donem), None
