FROM python:3.11.11-slim
WORKDIR /app
COPY requirements.lock pyproject.toml README.md ./
RUN pip install --no-cache-dir -r requirements.lock
COPY src ./src
RUN pip install --no-cache-dir --no-deps --no-build-isolation .
EXPOSE 8000
CMD ["uvicorn", "voiceguard.api:app", "--host", "0.0.0.0", "--port", "8000"]
