FROM python:3.11-slim

ARG PIP_INDEX_URL=https://pypi.org/simple
ENV PIP_INDEX_URL=$PIP_INDEX_URL
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir -r backend/requirements.txt gunicorn

COPY backend ./backend
COPY app.js index.html styles.css README.md ./
COPY data ./data

ENV PORT=4173
EXPOSE 4173

HEALTHCHECK --interval=20s --timeout=8s --start-period=45s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:4173/api/health')" || exit 1

CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:4173", "--timeout", "120", "backend.app:app"]
