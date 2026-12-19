# AI-Based Fraud Detection System (Eğitim Amaçlı Prototip)

> Bu proje **eğitim amaçlı bir prototiptir**, gerçek bir dolandırıcılık tespit sistemi değildir.
> Tüm işlem verileri yapay olarak üretilir; gerçek kişi veya kurumlara ait değildir.

Finansal işlemlerdeki olağan dışı davranışları makine öğrenmesi ile tespit eden uçtan uca bir prototip:
sentetik veri üretimi → analiz → model → Python model API'si → Spring Boot backend → PostgreSQL → dashboard.

## Durum

- [x] Adım 1: Sentetik veri üretimi, temizleme ve keşifsel analiz
- [x] Adım 2: Model eğitimi, değerlendirme, açıklanabilirlik ve FastAPI model servisi
- [x] Adım 3: Spring Boot backend + PostgreSQL + işlem simülatörü
- [ ] Adım 4: Dashboard + Docker Compose

## Mimari

```
simulator/replay.py ──► Spring Boot backend ──► Python model API (FastAPI)
   (sentetik işlemler)    │  müşteri geçmişinden     │  skor + karar + "neden şüpheli"
                          │  bağlamı hesaplar        │
                          ▼                          │
                      PostgreSQL ◄───────────────────┘ (sonuç backend tarafından kaydedilir)
```

## Hızlı başlangıç (Docker ile, önerilen)

Gereken tek şey Docker Desktop. Python, Java veya Maven kurmana gerek yok.

```powershell
docker compose up --build
```

| Servis | Adres |
|---|---|
| Jupyter (notebook'lar, simülatör) | http://localhost:8888 |
| Model API dokümantasyonu | http://localhost:8000/docs |
| Backend istatistikleri | http://localhost:8080/api/stats |
| PostgreSQL | localhost:5432 (kullanıcı/şifre/db: `fraud`) |

İlk çalıştırmada sırayla (Jupyter > File > New > Terminal):

```bash
python data_generation/generate_transactions.py   # veri yoksa
python -m ml.train                                # model yoksa (veya 02 notebook'u)
python simulator/replay.py                        # müşterileri ve geçmişi yükler, son 1 günü canlı skorlar
```

Model dosyası (`models/fraud_model.joblib`) yoksa model API'si ve backend başlamaz. Önce Jupyter'de modeli eğit,
sonra `docker compose up` komutunu tekrar çalıştır.

### Backend API

| İstek | Açıklama |
|---|---|
| `POST /api/transactions` | Yeni işlemi skorlar ve kaydeder |
| `GET /api/transactions?suspiciousOnly=true` | Canlı skorlanan (şüpheli) işlemler, sayfalı |
| `GET /api/transactions/{transactionId}` | Tek işlem: skor, sebepler, hesaplanan bağlam |
| `GET /api/stats` | Özet ve simülasyon metrikleri (precision, recall, yanlış pozitif oranı) |
| `POST /api/customers`, `POST /api/transactions/import` | Simülatörün kullandığı toplu yükleme uçları |

## Yerel Python kurulumu (Docker'sız, isteğe bağlı)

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
backend/           Java Spring Boot backend (PostgreSQL, Flyway, model API istemcisi)
simulator/         Sentetik işlemleri backend'e gönderen simülatör
docker/            Jupyter imajı
models/            Eğitilen model (git'e eklenmez, python -m ml.train ile üretilir)
notebooks/         Analiz ve model notebook'ları
data/              Üretilen veriler (git'e eklenmez)
```
