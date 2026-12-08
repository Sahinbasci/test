"""Kurulum adım 1: sürüm ve ortam kontrolü.

Projede yeni bir Python not defterinin ilk hücresine yapıştırıp çalıştırın. Çıktıda veri yoktur;
yalnız sürüm ve ayar bilgisi vardır. Python 3.7 ya da üstü, pandas 1.x ya da 2.x gerekir.
"kütüphane API: var" ise kütüphane 2. adımdaki paketlerle kurulabilir.
"""
import sys

import dataiku
import numpy
import pandas

print("python", sys.version.split()[0], "·", sys.executable)  # yol kod ortamının adını taşır
print("pandas", pandas.__version__, "numpy", numpy.__version__)
try:
    import flask
    print("flask", getattr(flask, "__version__", "?"))
except Exception as hata:  # web uygulamasının arka ucu Flask ister
    print("flask yok:", type(hata).__name__)
    flask = None
if sys.version_info < (3, 7) or int(pandas.__version__.split(".")[0]) < 1 or flask is None:
    print("UYARI: bu kod ortamı uygun değil. Python 3.7 ya da üstü, pandas 1.x ya da 2.x ve Flask "
          "içeren bir kod ortamı gerekir (Dataiku yöneticisi açar). Not defteri, üç senaryo ve web "
          "uygulaması o kod ortamıyla çalıştırılır.")
istemci = dataiku.api_client()
proje = istemci.get_default_project()
print("proje", proje.project_key)
print("kütüphane API:", "var" if hasattr(proje, "get_library") else "yok")
try:
    print("dss", istemci.get_instance_info().raw.get("dssVersion"))
except Exception as hata:
    print("dss sürümü okunamadı:", type(hata).__name__)
try:  # DSS 12 ve sonrası: kullanıcının görebildiği bağlantı adları
    print("bağlantılar:", ", ".join(sorted(istemci.list_connections_names("all"))))
except Exception as hata:
    print("bağlantı adları okunamadı:", type(hata).__name__)
try:  # türleriyle liste yönetici yetkisi ister; S3 bağlantısı EC2 ya da S3 türüyle görünür
    baglantilar = istemci.list_connections()
    ogeler = (baglantilar.items() if isinstance(baglantilar, dict)
              else [(getattr(oge, "name", "?"), oge) for oge in baglantilar])
    for ad, tanim in ogeler:
        tur = tanim.get("type") if isinstance(tanim, dict) else getattr(tanim, "type", "?")
        if tur in ("Filesystem", "EC2", "S3"):
            print("bağlantı:", ad, tur)
except Exception as hata:
    print("bağlantı türleri okunamadı (yönetici yetkisi gerekir; S3 bağlantısının adını Dataiku "
          "yöneticisinden alın):", type(hata).__name__)
