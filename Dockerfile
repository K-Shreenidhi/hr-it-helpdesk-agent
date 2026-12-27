FROM python:3.13-slim
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download the embedding model and the voice now, so the first question isn't slow.
ENV FASTEMBED_CACHE_PATH=/opt/models VOICE_MODEL_PATH=/opt/models/voice
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')"
RUN python -m piper_tts.download_voices en_US-ljspeech-medium --data-dir /opt/models/voice
ENV HF_HUB_OFFLINE=1

COPY .streamlit .streamlit
COPY app app
COPY data data
COPY tests tests

# Don't run as root.
RUN useradd --create-home helpdesk && chown -R helpdesk /srv /opt/models
USER helpdesk

CMD ["python", "-m", "streamlit", "run", "app/ui.py", \
     "--server.address=0.0.0.0", "--server.headless=true", "--browser.gatherUsageStats=false"]
