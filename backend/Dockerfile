FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=8001
WORKDIR /srv/guia
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && mkdir -p static/data && chown 10001:10001 static/data
COPY app/ app/
COPY migrations/ migrations/
COPY alembic.ini .
USER 10001:10001
EXPOSE 8001
CMD ["sh", "-ec", ": \"${DATABASE_URL:?DATABASE_URL obrigatoria}\" \"${SECRET_KEY:?SECRET_KEY obrigatoria}\" \"${SUPPORT_API_KEY:?SUPPORT_API_KEY obrigatoria}\"; python -m alembic upgrade head; exec python -m uvicorn app.main:app --host 0.0.0.0 --port \"$PORT\""]
