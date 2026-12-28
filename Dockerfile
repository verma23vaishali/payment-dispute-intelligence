FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless procps \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e ".[app]"
EXPOSE 8501
# Build the demo on synthetic data, then serve the app. Use `disputes all` for real data.
CMD ["sh", "-c", "disputes all --sample && streamlit run src/disputes/app.py --server.address 0.0.0.0"]
