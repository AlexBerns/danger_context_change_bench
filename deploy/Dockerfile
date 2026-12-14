FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATASET_REPO=honigmann/danger_context_change_bench

WORKDIR /app

RUN pip install --no-cache-dir huggingface_hub && \
    python -c "import os; from huggingface_hub import snapshot_download; snapshot_download(os.environ['DATASET_REPO'], repo_type='dataset', allow_patterns='data/*.jsonl', local_dir='/data')"

COPY site/server.py /app/server.py
COPY site/index.html /app/index.html

RUN useradd --create-home viewer && chown -R viewer:viewer /app /data
USER viewer

EXPOSE 7860
CMD ["python", "/app/server.py", "--host", "0.0.0.0", "--port", "7860", "--data-dir", "/data/data", "--download-base", "https://huggingface.co/datasets/honigmann/danger_context_change_bench/resolve/main/data"]
