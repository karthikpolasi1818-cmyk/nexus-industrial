FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ARG INSTALL_XGBOOST=0
RUN if [ "$INSTALL_XGBOOST" = "1" ]; then pip install --no-cache-dir xgboost==3.0.2; fi
COPY nexus nexus
COPY scripts scripts
EXPOSE 8000
CMD ["python","-m","uvicorn","nexus.api:app","--host","0.0.0.0","--port","8000"]
