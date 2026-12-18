# AI-Based Fraud Detection System (Eğitim Amaçlı Prototip)

> Bu proje **eğitim amaçlı bir prototiptir**, gerçek bir dolandırıcılık tespit sistemi değildir.
> Tüm işlem verileri yapay olarak üretilir; gerçek kişi veya kurumlara ait değildir.

Finansal işlemlerdeki olağan dışı davranışları makine öğrenmesi ile tespit eden uçtan uca bir prototip:
sentetik veri üretimi → analiz → model → Python model API'si → Spring Boot backend → PostgreSQL → dashboard.

## Durum

- [x] Adım 1: Sentetik veri üretimi, temizleme ve keşifsel analiz
- [ ] Adım 2: Model eğitimi ve değerlendirme (precision/recall, yanlış pozitif oranı, açıklanabilirlik)
- [ ] Adım 3: Spring Boot backend + PostgreSQL
- [ ] Adım 4: Dashboard + Docker Compose

## Kurulum (Windows / PowerShell)

Python 3.12 önerilir.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Adım 1'i çalıştırma

```powershell
python data_generation/generate_transactions.py   # data/transactions.csv üretir (~250 bin işlem, ~%1 dolandırıcılık)
python -m jupyter lab                              # notebooks/01_data_cleaning_eda.ipynb'yi aç ve çalıştır
```

## Klasör yapısı

```
data_generation/   Sentetik veri üretici
ml/                Temizleme ve özellik çıkarma (notebook ve API ortak kullanır)
notebooks/         Analiz ve model notebook'ları
data/              Üretilen veriler (git'e eklenmez)
```
