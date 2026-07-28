FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt pyproject.toml README.md ./
COPY quant_fullstack ./quant_fullstack
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir -e .

ENV PORT=8088
ENV PYTHONUNBUFFERED=1
EXPOSE 8088

CMD ["python", "-m", "quant_fullstack", "serve", "--host", "0.0.0.0", "--port", "8088"]
