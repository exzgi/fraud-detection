# Model API imajı. Proje kök klasöründen derlenir:
#   docker build -f model_api/Dockerfile -t fraud-model-api .
# Model dosyası imaja konmaz; çalışırken data/ ve models/ klasörleri bağlanır (bkz. docker-compose.yml).
# Model yoksa start.sh ilk açılışta veriyi üretip modeli eğitir.
FROM python:3.12-slim

WORKDIR /app
COPY model_api/requirements.txt model_api/requirements.txt
RUN pip install --no-cache-dir -r model_api/requirements.txt

COPY ml/ ml/
COPY data_generation/ data_generation/
COPY model_api/ model_api/

EXPOSE 8000
CMD ["sh", "model_api/start.sh"]
