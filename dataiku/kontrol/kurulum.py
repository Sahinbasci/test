"""Kurulum: hattın yazdığı veri kümelerini ve yönetilen klasörleri Dataiku projesinde oluşturur.

Bir Python not defterinde, kütüphane yapıştırıldıktan sonra çalıştırılır. Hücreler "# %%"
satırlarıyla ayrılır. Yalnız eksikleri oluşturur; var olan veri kümesine ve klasöre dokunmaz,
veri silmez. Adlar kütüphanedeki hat/veri_kumeleri.py dosyasından gelir.
Kullanılan API (DSS 9 ve sonrası): api_client().get_default_project(),
DSSProject.new_managed_dataset(ad).with_store_into(bağlantı).create(),
DSSProject.create_managed_folder(ad, folder_type, connection_name); bağlantı denetiminde
get_dataset(ad).get_settings().get_raw() ve get_managed_folder(kimlik).get_settings().
Veri kümeleri ve klasörler bir Dataiku bağlantısında tutulur: kurumda MinIO kovasını gösteren S3
bağlantısı (KLASOR_TURU "S3"; kova ve yol bağlantının ayarıdır), provada Dataiku'nun kendi
dosya sistemi bağlantıları (varsayılanlar). Bağlantı adı Dataiku yöneticisinden alınıp aşağıdaki
ilk hücrede yazılır. Proje hesabının kovada silme yetkisi olmalıdır: Dataiku veri kümesini her
yazışta eski dosyalarını silerek yazar.
"""
# %% 1. Ayarlar (bağlantı adlarını doldurun)
import dataiku

from hat import veri_kumeleri

BAGLANTI = "filesystem_managed"            # veri kümeleri; kurumda MinIO S3 bağlantısının adı
KLASOR_BAGLANTISI = "filesystem_folders"   # klasörler (ham_arsiv dahil); kurumda aynı S3 adı
KLASOR_TURU = "Filesystem"                 # S3 bağlantısında "S3"
BICIM = None  # veri kümesi biçimi; boşsa bağlantının varsayılanı (yönetici isterse "CSV_UNIX_GZIP")
DOSYA_KAYNAGI_VAR = False        # yöntemi "dosya" olan kaynak varsa True (kaynak_dosyalari)

proje = dataiku.api_client().get_default_project()


def _ad(oge):
    return oge["name"] if isinstance(oge, dict) else getattr(oge, "name", None)


var_olan_kumeler = {_ad(oge) for oge in proje.list_datasets()}
var_olan_klasorler = {_ad(oge) for oge in proje.list_managed_folders()}
print("projedeki veri kümesi:", len(var_olan_kumeler), "· klasör:", len(var_olan_klasorler))

# %% 2. Eksik veri kümeleri
def kume_olustur(ad, baglanti):
    try:
        yardimci = proje.new_managed_dataset(ad)
    except AttributeError:  # çok eski sürüm
        yardimci = proje.new_managed_dataset_creation_helper(ad)
    if BICIM:  # Parquet, Hadoop entegrasyonu olmayan sunucuda yazılamaz; CSV seçilir
        yardimci.with_store_into(baglanti, format_option_id=BICIM)
    else:
        yardimci.with_store_into(baglanti)
    yardimci.create()


istenen = list(veri_kumeleri.CIKTI) + list(veri_kumeleri.KONTROL)
for ad in istenen:
    if ad in var_olan_kumeler:
        print("var:", ad)
        continue
    kume_olustur(ad, BAGLANTI)
    print("oluşturuldu:", ad, "·", BAGLANTI)

# %% 3. Eksik yönetilen klasörler
klasorler = list(veri_kumeleri.KLASORLER)
if DOSYA_KAYNAGI_VAR:
    klasorler.append(veri_kumeleri.DOSYA_KLASORU)
for ad in klasorler:
    if ad in var_olan_klasorler:
        print("var:", ad)
        continue
    proje.create_managed_folder(ad, folder_type=KLASOR_TURU,
                                connection_name=KLASOR_BAGLANTISI)
    print("oluşturuldu:", ad, "·", KLASOR_BAGLANTISI)
print("Not: ham_arsiv kaynaklardan gelen ham veriyi tutar; projede yazma yetkisi yalnız "
      "senaryoları çalıştıran hesapta ve kurulumu yapan kişide olmalıdır "
      "(kurulum/README.md, 3. adım).")

# %% 4. Kaynak veri kümeleri (yalnız yöntemi "dataiku" olan kaynaklar)
# Ayar dosyası henüz yüklenmediyse hücre atlanır; yükledikten sonra yeniden çalıştırılır.
from hat import ayar as ayar_modulu
from hat.dataiku_ortam import DataikuOrtam

kurulum_ortami = DataikuOrtam()
kaynak_kumeleri = []
if kurulum_ortami.ayar_oku_varsa("kaynaklar.json") is None:
    print("ayarlar klasöründe kaynaklar.json yok: kaynak veri kümeleri denetlenmedi")
else:
    ayarlar = ayar_modulu.yukle(kurulum_ortami, "kaynaklar")  # BOM'lu dosya da okunur
    kaynak_kumeleri = list(veri_kumeleri.kaynak_veri_kumeleri(ayarlar))
    for ad in kaynak_kumeleri:
        durum = "var" if ad in var_olan_kumeler else "EKSİK, kaynağa bağlı olarak oluşturun"
        print(durum + ": " + ad)
print("Sonraki adım: ayarlar klasörüne params.json ve kaynaklar.json yüklenmediyse yükleyin "
      "(klasör > Dosya ekle) ve bu hücreyi yeniden çalıştırın, ardından aktarim_kontrol.py.")

# %% 5. Bağlantı denetimi (veri kümeleri ve klasörler hangi bağlantıda)
# 2. ve 3. hücre var olanlara dokunmaz: daha önce başka bağlantıda (ör. Dataiku'nun kendi
# diskinde) oluşturulmuş veri kümesi ya da klasör orada kalır. FARKLI satırı varsa, yalnız
# kurulumda ve içinde veri yokken, Flow'da o öğe silinip (Delete, "delete data" işaretli)
# 2. ve 3. hücre yeniden çalıştırılır.
def _baglantisi(nesne):
    ham = nesne.get_settings().get_raw()
    return ham.get("type"), (ham.get("params") or {}).get("connection")


farkli = []
for ad in istenen:
    try:
        tur, baglanti = _baglantisi(proje.get_dataset(ad))
    except Exception as hata:  # yetki ya da eski sürüm: veri kümesinin Settings sekmesine bakın
        print("bağlantısı okunamadı:", ad, type(hata).__name__)
        continue
    if baglanti != BAGLANTI:
        farkli.append(ad)
        print("FARKLI:", ad, "·", tur, "·", baglanti)
print("veri kümeleri:", len(istenen) - len(farkli), "/", len(istenen), "·", BAGLANTI)
for oge in proje.list_managed_folders():
    if _ad(oge) not in klasorler:
        continue
    kimlik = oge.get("id") if isinstance(oge, dict) else getattr(oge, "id", None)
    try:
        tur, baglanti = _baglantisi(proje.get_managed_folder(kimlik))
    except Exception as hata:
        print("bağlantısı okunamadı:", _ad(oge), type(hata).__name__)
        continue
    durum = "" if baglanti == KLASOR_BAGLANTISI else " · FARKLI"
    print("klasör {} · {} · {}{}".format(_ad(oge), tur, baglanti, durum))

# %% 6. Flow bölgeleri ve açıklamalar (isteğe bağlı; yalnız görünürlük, veriye dokunmaz)
# Hat Flow'da tarif kullanmaz, senaryo adımlarıyla yazar; Flow'u okuyan (ör. yayın onayında)
# hangi veri kümesinin ne olduğunu bölgelerden ve açıklamalardan görür. Kullanılan API (DSS 8
# ve sonrası): get_flow().list_zones() / create_zone(ad), bölge.add_item(öğe),
# get_dataset(ad).get_metadata() / set_metadata(). Hata verirse kurulum yine tamamdır.
ACIKLAMALAR = {
    "kaynak": "Kaynak tablo. Hat yalnız okur.",
    "ayna": "Hattın tablosu (görünürlük için ayna). Asıl kopya kalici_depo klasöründedir; "
            "elle değiştirilmez.",
    "kontrol": "Aktarım kontrolünün yazma-okuma denemesi.",
}
BOLGELER = (("Kaynaklar", "kaynak", kaynak_kumeleri),
            ("Hattın tabloları", "ayna", list(veri_kumeleri.CIKTI)),
            ("Kontrol", "kontrol", list(veri_kumeleri.KONTROL)))
KLASOR_BOLGESI = "Arşiv ve ayarlar"


def _bolge(akis, ad):
    for bolge in akis.list_zones():
        if getattr(bolge, "name", None) == ad:
            return bolge
    return akis.create_zone(ad)


def _acikla(kume, tur):
    """Etiketler eklenir; açıklama yalnız boşsa yazılır (elle yazılmış açıklama kalır)."""
    ust = kume.get_metadata()
    etiketler = sorted(set(ust.get("tags") or []) | {"avukat_perf", tur})
    if ust.get("description") and ust.get("tags") == etiketler:
        return
    ust["description"] = ust.get("description") or ACIKLAMALAR[tur]
    ust["tags"] = etiketler
    kume.set_metadata(ust)


try:
    akis = proje.get_flow()
    mevcut = {_ad(oge) for oge in proje.list_datasets()}
    for bolge_adi, tur, adlar in BOLGELER:
        bolge, sayi = _bolge(akis, bolge_adi), 0
        for ad in [a for a in adlar if a in mevcut]:
            kume = proje.get_dataset(ad)
            bolge.add_item(kume)
            _acikla(kume, tur)
            sayi += 1
        print("bölge:", bolge_adi, "·", sayi, "veri kümesi")
    bolge, sayi = _bolge(akis, KLASOR_BOLGESI), 0
    for oge in proje.list_managed_folders():
        if _ad(oge) in klasorler:
            kimlik = oge.get("id") if isinstance(oge, dict) else getattr(oge, "id", None)
            bolge.add_item(proje.get_managed_folder(kimlik))
            sayi += 1
    print("bölge:", KLASOR_BOLGESI, "·", sayi, "klasör")
except Exception as hata:  # eski sürüm ya da yetki: Flow'da elle (rehber, 3. adım)
    print("UYARI · Flow bölgeleri kurulamadı ({}: {}); isteğe bağlıdır, kurulum tamam.".format(
        type(hata).__name__, str(hata)[:200]))
