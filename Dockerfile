FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir \
    google-cloud-aiplatform \
    google-cloud-storage \
    google-cloud-texttospeech \
    google-genai \
    fastapi \
    uvicorn[standard] \
    reportlab \
    requests \
    google-adk
COPY config.py infinitum_agent.py storage_manager.py main.py index.html ./
ENV PORT=8080
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
