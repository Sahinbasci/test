"""Tek yazıcı: gecelik ve dönem sonu senaryoları aynı anda çalışmaz.

İkisi de çalışma kaydını ve yalnız eklenen tabloları okuyup bütünüyle yeniden yazar (bkz.
calisma.kaydet); aynı anda çalışırlarsa birinin yazdığı kaybolur ve bütünlük denetimi bunu
göremez. Her senaryo adımı başında diğer senaryonun o an çalışıp çalışmadığına Dataiku API'siyle
bakılır; çalışıyorsa adım hiçbir şey okumadan ve yazmadan durur, senaryo başarısız olur
(bildirim) ve diğeri bitince elle yeniden çalıştırılır. Aynı senaryonun ikinci kez başlamasını
Dataiku kendisi engeller. Senaryo kimlikleri kurulumdaki adlardır (kurulum/README.md, 6. bölüm).
Denetim yapılamazsa (senaryo bulunamadı, yetki) adım yine durur: kayıp riskiyle çalışmaktansa
çalışmamak yeğdir; neden iletide yazılır.
"""
GECELIK, DONEM_SONU = "AVUKAT_PERF_GECELIK", "AVUKAT_PERF_DONEM_SONU"


def denetle(proje, kendi):
    """kendi dışındaki senaryo şu an çalışıyorsa ya da bu denetlenemiyorsa hata verir.

    proje: Dataiku proje nesnesi (dataiku.api_client().get_default_project()).
    """
    if kendi not in (GECELIK, DONEM_SONU):
        raise ValueError("bilinmeyen senaryo: " + str(kendi))
    diger = DONEM_SONU if kendi == GECELIK else GECELIK
    try:
        calisan = proje.get_scenario(diger).get_current_run()
    except Exception as hata:
        raise RuntimeError("Tek yazıcı denetimi yapılamadı: {} senaryosunun durumu okunamadı "
                           "({}). Senaryo kimliğini ve yetkiyi denetleyin; bu çalışma hiçbir "
                           "şey yazmadan durdu.".format(diger, type(hata).__name__))
    if calisan is not None:
        raise RuntimeError("{} senaryosu şu an çalışıyor; iki senaryo aynı anda çalışırsa "
                           "çalışma kaydının bir kısmı kaybolur. Bu çalışma hiçbir şey yazmadan "
                           "durdu; {} bitince yeniden çalıştırın.".format(diger, diger))
