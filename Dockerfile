FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements.txt && groupadd -g 10001 app && useradd -u 10001 -g app -M app && mkdir /data && chown app:app /data
COPY creativegraph ./creativegraph
COPY web ./web
USER app
EXPOSE 8000
CMD ["uvicorn","creativegraph.api:create_app","--factory","--host","0.0.0.0","--port","8000"]
