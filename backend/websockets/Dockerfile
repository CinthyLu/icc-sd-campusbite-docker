# Hecho con IA, verificado y comprobado por Cinthya Catalina Ramón Morocho
FROM python:3.14.0-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY contracts ./contracts

RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8765
CMD ["python", "-m", "backend.websockets.servidor"]
