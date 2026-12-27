FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY run.py config.yaml ./
RUN python -c "from pathlib import Path; from run import app_version; Path('VERSION').write_text(app_version(Path('config.yaml')) + '\n', encoding='utf-8')"
RUN ln -s /data/config.json /app/config.json && ln -s /data/history /app/data
CMD ["python", "/app/run.py"]
