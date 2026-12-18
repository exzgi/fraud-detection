# Jupyter + proje Python paketleri. Windows'ta yerel Python kullanılamadığında
# (ör. Akıllı Uygulama Denetimi engellediğinde) tüm Python işleri bu container'da çalışır.
FROM python:3.12-slim
WORKDIR /workspace
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
EXPOSE 8888 8000
CMD ["python", "-m", "jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root", \
     "--IdentityProvider.token=", "--ServerApp.password=", "--ServerApp.root_dir=/workspace"]
