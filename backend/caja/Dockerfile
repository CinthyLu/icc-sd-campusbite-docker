
# Hecho con IA, pendiente de verificacion por Domenica Uyunkar
FROM python:3.14.0-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY contracts ./contracts

RUN useradd --create-home --uid 10001 app
USER app

EXPOSE 8001 50051
CMD ["python", "-m", "uvicorn", "backend.caja.main:app", "--host", "0.0.0.0", "--port", "8001"]
