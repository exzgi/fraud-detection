# Model API imajı. Proje kök klasöründen derlenir:
#   docker build -f model_api/Dockerfile -t fraud-model-api .
# Önce modeli eğitmiş olmalısın (models/fraud_model.joblib): python -m ml.train
FROM python:3.12-slim

WORKDIR /app
COPY model_api/requirements.txt model_api/requirements.txt
RUN pip install --no-cache-dir -r model_api/requirements.txt

COPY ml/ ml/
COPY model_api/ model_api/
COPY models/fraud_model.joblib models/fraud_model.joblib

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "model_api.app:app", "--host", "0.0.0.0", "--port", "8000"]
