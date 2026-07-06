FROM python:3.12-slim

WORKDIR /app

# report_agent's filesystem MCP tool spawns the official filesystem MCP server via
# `npx` at runtime (tools/fs_mcp_toolset.py) — Node.js isn't in the base image.
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Cloud Run requires the app to listen on $PORT (default 8080)
ENV PORT=8080

# ADK serves the agent via uvicorn
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port $PORT"]
