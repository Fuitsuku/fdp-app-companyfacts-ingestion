FROM python:3.15-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONNUNBUFFERED=1 \
    USER_AGENT="value investing: fukuzaki.mitsuaki@gmail.com" \
    ZIPPED_BULK_NAME="bulk.zip" \
    DAILY_INDEX_NAME="daily_index.idx" \
    OUTPUT_DIR="./tmp/" \
    BUCKET_NAME="fdp-bronze-dev-us-east1-bucket" \
    PROJECT_ID="fdp-dev-mitsuaki"

WORKDIR /app

RUN pip install --no-cache-dir pipenv
COPY Pipfile Pipfile.lock ./
RUN pipenv install --system --deploy

COPY src ./src

CMD ["python", "-m", "src.main"]