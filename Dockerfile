# AgendaUBS — imagem da API (FastAPI + Uvicorn)
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    AGENDAUBS_DB=/dados/agendaubs.db

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY ml ./ml
COPY knowledge ./knowledge

# usuário sem privilégios (boa prática de segurança)
RUN useradd --create-home agendaubs && mkdir -p /dados && chown agendaubs /dados
USER agendaubs
VOLUME ["/dados"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/fhir/metadata')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
