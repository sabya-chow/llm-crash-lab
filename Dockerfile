# For a shared copy, for example a Hugging Face Space (Docker type, port 7860).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libmagic1 && rm -rf /var/lib/apt/lists/*
RUN useradd -m app
WORKDIR /home/app/lab
COPY . .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir "garak==0.18.0" "streamlit>=1.58,<2" && chown -R app /home/app
USER app
ENV CRASHLAB_PUBLIC=1
EXPOSE 7860
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=7860"]
