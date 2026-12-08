"""Kaynak keşfi: veritabanında gereken tabloları ve sütunları bulmak için.

Projede yeni bir Python not defterinin bir hücresine yapıştırın. Kütüphane gerekmez. Üstteki
ayarları doldurup hücreyi her seferinde yeniden çalıştırın; ayarlara göre şu adımlar yapılır:

1. TABLO boşsa: BAGLANTI'daki tablolarda adı ARANACAK sözcüklerini içeren sütunları arar, aday
   tabloları eşleşen sütun sayısına göre sıralar (veritabanı kataloğundan; tablo okunmaz).
2. TABLO doluysa: o tablonun sütunlarını ve türlerini, satır sayısını, her sütunun doluluk
   oranını, tarih ve sayı sütunlarının en küçük ve en büyük değerini verir (tek sorgu, toplu
   sayılar). KOD_SUTUNLARI'ndaki sütunların aldığı değerleri ve adetlerini listeler.
3. TABLO ile birlikte DOSYA_SUTUNU ve DOSYA_NO doluysa: o dosyanın satırlarını gösterir; ekrandaki
   değerlerle karşılaştırıp doğru tabloyu bulduğunuzu doğrulamak için. BU ÇIKTI PAYLAŞILMAZ.
4. ESLEME doluysa: her kaynak için Dataiku'da SQL query tarifine (çıktısı kaynak_* veri kümesi)
   yapıştırılacak sorguyu ve ayarlar klasöründeki kaynaklar_ek.json'a eklenecek parçayı yazar.

Yalnız okur (SELECT); hiçbir tabloya yazmaz. 1, 2 ve 4'ün çıktısı satır verisi içermez; 2'nin
en küçük ve en büyük değerleri ile kod değerleri paylaşılmadan önce gözden geçirilir.
"""
import json
import re

import dataiku
from dataiku import SQLExecutor2

BAGLANTI = ""  # veritabanı bağlantısının Dataiku'daki adı (Catalog > Database Explorer)
TUR = ""  # boşsa bulunur; elle: oracle | sqlserver | teradata | genel (PostgreSQL, Snowflake)
SEMALAR = []  # aramayı daraltmak için şema adları; boşsa hepsi
ARANACAK = ["AVUKAT", "ATAMA", "IPTAL", "RUCU", "ESAS", "BAKIYE", "TAHSIL", "BRANS", "SKOR"]
TABLO = ""  # "SEMA.TABLO" biçiminde, aday listesinden seçilen tablo
KOD_SUTUNLARI = []  # değer listesi istenen kod sütunları (ör. branş, rücu kodu); kişi verisi değil
DOSYA_SUTUNU, DOSYA_NO = "", ""  # yalnız doğrulama için
ESLEME = {}  # {"dosya": {"tablo": "SEMA.TABLO", "alanlar": {"KAYNAK_SUTUNU": "dosya_no"}}}

AD_KALIBI = re.compile(r"^[A-Za-z0-9_$#]+$")
TUTUCU_YIL = (1950, 2900)  # bu yıldan önce ya da bu yıl ve sonrası: yer tutucu tarih olabilir
SAYI_TARIH = ("DATE", "TIME", "NUM", "INT", "DEC", "FLOAT", "DOUBLE", "REAL")
# tür: (katalog sorgusu, sütun adı alanı, tablo adı alanı, şema alanı)
KATALOG = {
    "oracle": ("SELECT owner AS sema, table_name AS tablo, column_name AS sutun, "
               "data_type AS tur FROM all_tab_columns WHERE {}",
               "column_name", "table_name", "owner"),
    "sqlserver": ("SELECT table_schema AS sema, table_name AS tablo, column_name AS sutun, "
                  "data_type AS tur FROM information_schema.columns WHERE {}",
                  "column_name", "table_name", "table_schema"),
    "teradata": ("SELECT TRIM(DatabaseName) AS sema, TRIM(TableName) AS tablo, "
                 "TRIM(ColumnName) AS sutun, ColumnType AS tur FROM DBC.ColumnsV WHERE {}",
                 "ColumnName", "TableName", "DatabaseName"),
    "genel": ("SELECT table_schema AS sema, table_name AS tablo, column_name AS sutun, "
              "data_type AS tur FROM information_schema.columns WHERE {}",
              "column_name", "table_name", "table_schema"),
}
DENEMELER = (("oracle", "SELECT 1 AS x FROM dual"), ("teradata", "SELECT 1 AS x FROM DBC.DBCInfoV"),
             ("sqlserver", "SELECT @@VERSION AS x"), ("genel", "SELECT 1 AS x"))


def sorgu(metin):
    sonuc = SQLExecutor2(connection=BAGLANTI).query_to_df(metin)
    sonuc.columns = [str(c).lower() for c in sonuc.columns]
    return sonuc


def ad(metin):
    """Tanımlayıcıyı doğrular; tırnak, boşluk ya da noktalı virgül içeren ad reddedilir."""
    if not AD_KALIBI.match(metin):
        raise ValueError("geçersiz ad: {}".format(metin))
    return metin


def tablo_adi(tam_ad):
    return ".".join(ad(parca) for parca in tam_ad.split("."))


def sutun_adi(tur, sutun):
    return "[{}]".format(ad(sutun)) if tur == "sqlserver" else '"{}"'.format(ad(sutun))


def deger(metin):
    return "'" + str(metin).replace("'", "''") + "'"


def lehce():
    """Veritabanı türü: TUR verilmişse o; değilse Dataiku'ya sorulur, olmazsa denenir."""
    if TUR:
        return TUR
    try:
        tur = dataiku.api_client().get_connection(BAGLANTI).get_info().get_type().lower()
    except Exception:  # bağlantı ayrıntısını okuma yetkisi olmayabilir; deneme sorgusuna geçilir
        tur = ""
    for ad_, anahtar in (("oracle", "oracle"), ("sqlserver", "sqlserver"),
                         ("sqlserver", "synapse"), ("teradata", "teradata")):
        if anahtar in tur:
            return ad_
    if tur:
        return "genel"
    for ad_, deneme in DENEMELER:
        try:
            sorgu(deneme)
            return ad_
        except Exception:  # bu türde değil; sıradaki denenir
            continue
    raise RuntimeError("veritabanı türü belirlenemedi; BAGLANTI adını ya da TUR'u denetleyin")


def katalogda_ara(tur):
    sablon, sutun_alani, _, sema_alani = KATALOG[tur]
    kosul = "(" + " OR ".join("UPPER({}) LIKE '%{}%'".format(sutun_alani, ad(s.upper()))
                              for s in ARANACAK) + ")"
    if SEMALAR:
        kosul += " AND UPPER({}) IN ({})".format(
            sema_alani, ", ".join(deger(ad(s).upper()) for s in SEMALAR))
    bulunan = sorgu(sablon.format(kosul))
    if bulunan.empty:
        print("Eşleşen sütun yok. ARANACAK ya da SEMALAR'ı değiştirin.")
        return
    ozet = (bulunan.groupby(["sema", "tablo"])["sutun"]
            .agg(eslesen="count", sutunlar=lambda s: ", ".join(sorted(s))).reset_index()
            .sort_values(["eslesen", "sema", "tablo"], ascending=[False, True, True]))
    print("Aday tablolar ({}; {} tablo, ilk 50):".format(tur, len(ozet)))
    print(ozet.head(50).to_string(index=False))


def tablo_semasi(tur):
    sablon, _, tablo_alani, sema_alani = KATALOG[tur]
    parcalar = TABLO.split(".")
    kosul = "UPPER({}) = {}".format(tablo_alani, deger(ad(parcalar[-1]).upper()))
    if len(parcalar) > 1:
        kosul += " AND UPPER({}) = {}".format(sema_alani, deger(ad(parcalar[0]).upper()))
    return sorgu(sablon.format(kosul))[["sutun", "tur"]].reset_index(drop=True)


def profil(tur):
    sema = tablo_semasi(tur)
    if sema.empty:
        print("Tablo katalogda bulunamadı:", TABLO)
        return
    secimler = ["COUNT(*) AS toplam"]
    for i, (sutun, tur_adi) in enumerate(zip(sema["sutun"], sema["tur"])):
        s = sutun_adi(tur, sutun)
        secimler.append("COUNT({}) AS d{}".format(s, i))
        if any(k in str(tur_adi).upper() for k in SAYI_TARIH):
            secimler.append("MIN({0}) AS k{1}, MAX({0}) AS b{1}".format(s, i))
    sonuc = sorgu("SELECT {} FROM {}".format(", ".join(secimler), tablo_adi(TABLO))).iloc[0]
    toplam = int(sonuc["toplam"])
    sema["doluluk_yuzde"] = [round(100.0 * int(sonuc["d{}".format(i)]) / toplam, 1)
                             if toplam else None for i in range(len(sema))]
    sema["en_kucuk"] = [sonuc.get("k{}".format(i), "") for i in range(len(sema))]
    sema["en_buyuk"] = [sonuc.get("b{}".format(i), "") for i in range(len(sema))]
    print("{} · {} satır".format(TABLO, toplam))
    print(sema.to_string(index=False))
    tutucu = yer_tutucu_tarihler(sema)
    if tutucu:
        print("\nUYARI · yer tutucu tarih olabilir (ör. açık uç 9999-12-31): {}. Kalite kapısı "
              "bunları durdurur; sorguda NULL'a çevirin: CASE WHEN SUTUN >= DATE '{}-01-01' "
              "OR SUTUN < DATE '{}-01-01' THEN NULL ELSE SUTUN END".format(
                  ", ".join(tutucu), TUTUCU_YIL[1], TUTUCU_YIL[0]))
    for sutun in KOD_SUTUNLARI:
        s = sutun_adi(tur, sutun)
        degerler = sorgu("SELECT {0} AS deger, COUNT(*) AS adet FROM {1} GROUP BY {0}".format(
            s, tablo_adi(TABLO))).sort_values("adet", ascending=False)
        print("\nDeğerler · {} ({} farklı, ilk 50):".format(sutun, len(degerler)))
        print(degerler.head(50).to_string(index=False))


def yer_tutucu_tarihler(sema):
    """Tarih sütunlarından en küçük ya da en büyük değeri TUTUCU_YIL dışında olanlar."""
    bulunan = []
    for sutun, tur_adi, kucuk, buyuk in zip(sema["sutun"], sema["tur"], sema["en_kucuk"],
                                            sema["en_buyuk"]):
        if not any(k in str(tur_adi).upper() for k in ("DATE", "TIME")):
            continue
        yillar = [int(str(d)[:4]) for d in (kucuk, buyuk) if str(d)[:4].isdigit()]
        if any(y < TUTUCU_YIL[0] or y >= TUTUCU_YIL[1] for y in yillar):
            bulunan.append(sutun)
    return bulunan


def dosyayi_goster(tur):
    sonuc = sorgu("SELECT * FROM {} WHERE {} = {}".format(
        tablo_adi(TABLO), sutun_adi(tur, DOSYA_SUTUNU), deger(DOSYA_NO)))
    print("\nDOĞRULAMA · {} satır (bu çıktı paylaşılmaz):".format(len(sonuc)))
    print(sonuc.head(20).T.to_string())


def taslak():
    ek = {"kaynaklar": {}}
    for kaynak, tanim in ESLEME.items():
        ek["kaynaklar"][kaynak] = {"yontem": "dataiku"}
        # Takma ad tırnaklıdır: Oracle ve Snowflake tırnaksız adı büyük harfe çevirir.
        secim = ",\n       ".join('{} AS "{}"'.format(ad(k), ad(h))
                                  for k, h in tanim["alanlar"].items())
        print("\n-- {}: Dataiku'da SQL query tarifi; çıktısı kaynaklar.json'daki veri_kumesi "
              "(WITH kullanılmaz)\nSELECT {}\nFROM {}".format(kaynak, secim,
                                                               tablo_adi(tanim["tablo"])))
    print("\nNot: kimlik sütunları (dosya no, avukat kodu, atama referansı) veritabanında sayıysa "
          "sorguda metne çevirin (Oracle: TO_CHAR(SUTUN)); ondalık okunan büyük sayı yuvarlanır. "
          "Açık uç ya da yer tutucu tarihi (9999-12-31, 1900-01-01) sorguda NULL'a çevirin.")
    print("\nkaynaklar_ek.json parçası (sorgu sütunları sözleşme adlarıyla döndürdüğü için "
          "alan_eslemesi gerekmez):")
    print(json.dumps(ek, ensure_ascii=False, indent=2))


if not BAGLANTI:
    print("BAGLANTI boş: Catalog > Database Explorer'da görünen bağlantı adını yazın.")
else:
    LEHCE = lehce()
    print("Veritabanı türü:", LEHCE)
    if TABLO:
        profil(LEHCE)
        if DOSYA_SUTUNU and DOSYA_NO:
            dosyayi_goster(LEHCE)
    elif ARANACAK:
        katalogda_ara(LEHCE)
    if ESLEME:
        taslak()
