FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt streamlit pandas

# Copy the full project so ui/ can import from infra/, tools/, etc.
COPY . .

ENV PORT=8501
ENV PIC_BACKEND_URL=http://pic-agent:8080

EXPOSE 8501

CMD ["streamlit", "run", "ui/app.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true"]
