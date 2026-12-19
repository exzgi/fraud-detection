# AI-Based Fraud Detection System

> **Eğitim amaçlı bir prototiptir, gerçek bir dolandırıcılık tespit sistemi değildir.**
> Tüm işlem verileri yapay olarak üretilmiştir; gerçek kişi veya kurumlara ait değildir.

Finansal işlemlerdeki olağan dışı davranışları makine öğrenmesiyle tespit eden uçtan uca bir prototip.
Sentetik veri üretiminden model eğitimine, Java backend'den veritabanına ve dashboard'a kadar tüm akış
tek bir `docker compose up` komutuyla çalışır.

*English summary: An end-to-end educational fraud detection prototype. Synthetic transactions are scored in
real time by a scikit-learn model served via FastAPI, orchestrated by a Spring Boot backend that computes
behavioural features from PostgreSQL history, stores explainable results, and shows them on a Thymeleaf
dashboard. Emphasis on imbalanced data, precision/recall trade-offs, false positive rate and explainability.*

![Dashboard](docs/screenshots/dashboard.png)

## Öne çıkanlar

- **Sentetik veri:** 2.000 müşteri, 90 gün, ~254 bin işlem; ~%1 dolandırıcılık. Dört senaryo var: hesap ele geçirme,
  kart testi, olağan dışı tutar ve peş peşe transfer. Gerçekçilik için "şüpheli görünen ama normal" davranışlar da eklendi.
- **Davranışsal özellikler:** Tutar / müşteri ortalaması, gece, farklı şehir, yeni cihaz, işlem hızı, son 24 saatteki harcama.
  Hepsi yalnızca işlemden *önceki* veriyle hesaplanır, böylece veri sızıntısı olmaz.
- **Dengesiz veriye uygun değerlendirme:** Zaman bazlı train/test ayrımı, `class_weight`, PR-AUC, precision, recall.
- **Yanlış pozitif odaklı karar eşiği:** Eşik, normal işlemlerin en fazla ~%0,5'i yanlışlıkla işaretlenecek şekilde seçildi.
- **Açıklanabilirlik:** Her şüpheli işlem için "neden şüpheli?" sebepleri üretilir, örneğin *"Tutar, müşterinin
  ortalama harcamasının 15.4 katı"*.
- **Uçtan uca sistem:** Spring Boot backend müşteri geçmişini PostgreSQL'den hesaplar, Python model API'sine sorar,
  sonucu sebepleriyle birlikte kaydeder ve dashboard'da gösterir.

## Mimari

```
                       ┌──────────────────────────┐
 simulator/replay.py ─►│  Spring Boot backend     │──── POST /predict ───►┌──────────────────────┐
 Dashboard (Thymeleaf) │  · müşteri geçmişinden   │                       │  Model API (FastAPI) │
 REST API              │    bağlam hesaplar (SQL) │◄── skor + sebepler ───│  Random Forest       │
                       │  · sonucu kaydeder       │                       │  + açıklama          │
                       └────────────┬─────────────┘                       └──────────────────────┘
                                    │ JPA / JDBC + Flyway
                                    ▼
                             ┌─────────────┐
                             │ PostgreSQL  │  customers · transactions · transaction_reasons
                             └─────────────┘
```

| Katman | Teknolojiler |
|---|---|
| Veri ve model | Python, Pandas, NumPy, scikit-learn, Matplotlib, Jupyter |
| Model servisi | FastAPI, Uvicorn, Pydantic |
| Backend | Java 21, Spring Boot 4 (Web MVC, Data JPA, Validation, RestClient), Flyway, Thymeleaf |
| Veritabanı | PostgreSQL 18 |
| Altyapı | Docker, Docker Compose |

## Sonuçlar

**Model karşılaştırması** (son 20 günlük test verisi, eşik validation verisinde seçildi):

| Model | PR-AUC | Precision | Recall | Yanlış pozitif oranı |
|---|---|---|---|---|
| **Random Forest** | **0.977** | 0.63 | 0.99 | %0.56 |
| Gradient Boosting | 0.976 | 0.59 | 0.99 | %0.67 |
| Logistic Regression | 0.588 | 0.57 | 0.78 | %0.58 |
| Isolation Forest (gözetimsiz) | 0.547 | 0.49 | 0.55 | %0.55 |
| *Basit kural (gece / farklı şehir / yeni cihaz)* | – | 0.06 | 0.58 | – |

**Canlı simülasyon** (son 1 günün 2.745 işlemi backend üzerinden tek tek skorlandı): 16 dolandırıcılığın 16'sı
yakalandı, 15 normal işlem yanlışlıkla işaretlendi (yanlış pozitif oranı %0.55). Backend'in hesapladığı skorlar,
notebook'taki çevrimdışı hesaplamayla birebir uyumlu.

> Sentetik veri, senaryoları kendimiz tasarladığımız için gerçek veriden çok daha kolaydır. Bu sayılar gerçek
> dünyada beklenecek performansı göstermez. Ayrıntılar için **Sınırlamalar** bölümüne bakın.

![İşlem detayı](docs/screenshots/transaction-detail.png)

## Hızlı başlangıç

Gereken tek şey [Docker Desktop](https://www.docker.com/products/docker-desktop/). Python, Java veya Maven kurmana gerek yok.

```powershell
docker compose up --build
```

İlk açılışta model API'si sentetik veriyi üretir ve modeli eğitir (1-2 dakika). Backend, model hazır olunca başlar.
Ardından Jupyter'de (http://localhost:8888 > File > New > Terminal) simülatörü çalıştır:

```bash
python simulator/replay.py    # müşterileri ve geçmişi yükler, son 1 günü canlı skorlar (~2 dakika)
```

Sonuçları http://localhost:8080 adresinde görebilirsin. Analiz ve model notebook'ları `notebooks/` klasöründe.

| Servis | Adres |
|---|---|
| Dashboard | http://localhost:8080 |
| Backend istatistikleri (JSON) | http://localhost:8080/api/stats |
| Model API dokümantasyonu | http://localhost:8000/docs |
| Jupyter | http://localhost:8888 |
| PostgreSQL | localhost:5433 (kullanıcı / şifre / db: `fraud`, sadece yerel geliştirme için) |

## Backend API

| İstek | Açıklama |
|---|---|
| `POST /api/transactions` | Yeni işlemi skorlar, kaydeder ve sonucu döndürür |
| `GET /api/transactions?suspiciousOnly=true&page=0&size=20` | Canlı skorlanan işlemler (sayfalı) |
| `GET /api/transactions/{transactionId}` | Tek işlem: skor, sebepler, hesaplanan müşteri bağlamı |
| `GET /api/stats` | Özet ve simülasyon metrikleri (precision, recall, yanlış pozitif oranı) |
| `POST /api/customers`, `POST /api/transactions/import` | Simülatörün kullandığı toplu yükleme uçları |

Hatalar RFC 9457 *Problem Details* formatında döner: bilinmeyen müşteri `404`, tekrar eden işlem `409`,
model API'sine ulaşılamazsa `503`.

## Tasarım kararları

- **Zamana göre ayırma:** Model geçmişle eğitilir, gelecekle test edilir. Rastgele ayırma sonuçları olduğundan iyi gösterirdi.
- **Accuracy yerine PR-AUC:** Her işleme "normal" diyen bir model bile %99 doğruluk alır.
- **Eşik iş kuralından gelir:** "Müşterilerin en fazla ~%0,5'ini rahatsız et" kuralı, eşiği belirleyen temel kriter.
- **Aynı özellik tanımı iki dilde:** Python'da `ml/features.py`, Java'da `CustomerContextQuery` aynı tanımları kullanır.
  Bu tutarlılık canlı skorların çevrimdışı skorlarla karşılaştırılmasıyla doğrulandı.
- **Açıklama yöntemi:** Her özellik "tipik normal işlem" değerine çekilip skordaki düşüşe bakılır. Bu yöntem
  modelden bağımsız, hızlı ve okunması kolay (SHAP'ın sadeleştirilmiş bir versiyonu).

## Sınırlamalar

- **Veri yapay ve kolay:** Gerçek dolandırıcılar davranışlarını sürekli değiştirir. Gerçek verilerde metrikler çok daha düşüktür.
- **Etiketler anında biliniyor:** Gerçekte bir işlemin dolandırıcılık olduğu haftalar sonra anlaşılır. Dashboard'daki
  "gerçek etiket" ve simülasyon metrikleri sadece bu prototip içindir.
- **Kavram kayması:** Model zamanla eskir. İzleme ve düzenli yeniden eğitim bu projenin kapsamında değil.
- **Güvenlik:** Kimlik doğrulama yok, şifreler sabit. Sadece yerel geliştirme için uygundur.

## Klasör yapısı

```
data_generation/   Sentetik veri üretici
ml/                Temizleme, özellikler, model eğitimi ve açıklama (notebook ve API ortak kullanır)
notebooks/         01: veri temizleme ve analiz · 02: model eğitimi ve değerlendirme
model_api/         FastAPI model servisi ve Dockerfile
backend/           Spring Boot backend: REST API, dashboard, Flyway şeması
simulator/         Sentetik işlemleri backend'e gönderen simülatör
docker/            Jupyter imajı
docs/screenshots/  README görselleri
data/, models/     Üretilen veri ve model (git'e eklenmez)
```

## Docker'sız yerel Python kurulumu (isteğe bağlı)

Python 3.12 önerilir. Windows'ta Akıllı Uygulama Denetimi açıksa scikit-learn'ün dosyaları engellenebilir. Bu durumda Docker'ı kullan.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m jupyter lab
```
