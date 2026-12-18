# AI-Based Fraud Detection System (Eğitim Amaçlı Prototip)

> Bu proje **eğitim amaçlı bir prototiptir**, gerçek bir dolandırıcılık tespit sistemi değildir.
> Tüm işlem verileri yapay olarak üretilir; gerçek kişi veya kurumlara ait değildir.

Finansal işlemlerdeki olağan dışı davranışları makine öğrenmesi ile tespit eden uçtan uca bir prototip:
sentetik veri üretimi → analiz → model → Python model API'si → Spring Boot backend → PostgreSQL → dashboard.

## Durum

- [x] Adım 1: Sentetik veri üretimi, temizleme ve keşifsel analiz
- [x] Adım 2: Model eğitimi, değerlendirme, açıklanabilirlik ve FastAPI model servisi
- [ ] Adım 3: Spring Boot backend + PostgreSQL
- [ ] Adım 4: Dashboard + Docker Compose

## Kurulum (Windows / PowerShell)

Python 3.12 önerilir.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Alternatif: Python'u Docker içinde çalıştırma

Windows'ta yerel Python paketleri engellenirse (ör. Akıllı Uygulama Denetimi) Jupyter'i Docker'da çalıştır.
Docker Desktop açık olmalı:

```powershell
docker compose -f docker-compose.dev.yml up --build
```

Tarayıcıda http://localhost:8888 adresini aç. Model API'si için Jupyter'de File > New > Terminal açıp:
`python -m uvicorn model_api.app:app --host 0.0.0.0 --port 8000` → http://localhost:8000/docs

## Adım 1'i çalıştırma

```powershell
python data_generation/generate_transactions.py   # data/transactions.csv üretir (~250 bin işlem, ~%1 dolandırıcılık)
python -m jupyter lab                              # notebooks/01_data_cleaning_eda.ipynb'yi aç ve çalıştır
```

## Adım 2'yi çalıştırma

```powershell
python -m pip install -r requirements.txt          # sürümler sabitlendi, bir kez yeniden çalıştır
python -m jupyter lab                              # notebooks/02_model_training.ipynb'yi aç ve çalıştır
python -m uvicorn model_api.app:app --port 8000    # model API'sini başlatır
```

Notebook yerine komut satırından eğitmek için: `python -m ml.train`

API çalışırken tarayıcıda http://localhost:8000/docs adresini aç. `POST /predict` → "Try it out" → "Execute" ile örnek bir işlemi skorlayabilirsin.

### Sonuçlar (sentetik test verisi, son 20 gün)

| Model | PR-AUC | Precision | Recall | Yanlış pozitif oranı |
|---|---|---|---|---|
| Random Forest | 0.977 | 0.63 | 0.99 | %0.56 |
| Gradient Boosting | 0.976 | 0.59 | 0.99 | %0.67 |
| Logistic Regression | 0.588 | 0.57 | 0.78 | %0.58 |
| Isolation Forest (gözetimsiz) | 0.547 | 0.49 | 0.55 | %0.55 |

Eşik, yanlış pozitif oranı ≤ %0.5 olacak şekilde validation verisinde seçildi. Sentetik veri gerçek veriden çok daha kolay olduğu için bu sayılar gerçek dünyada beklenecek performansı yansıtmaz.

## Klasör yapısı

```
data_generation/   Sentetik veri üretici
ml/                Temizleme, özellikler, model eğitimi ve açıklama (notebook ve API ortak kullanır)
model_api/         FastAPI model servisi ve Dockerfile
models/            Eğitilen model (git'e eklenmez, python -m ml.train ile üretilir)
notebooks/         Analiz ve model notebook'ları
data/              Üretilen veriler (git'e eklenmez)
```
