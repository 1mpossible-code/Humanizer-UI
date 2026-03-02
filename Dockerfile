FROM python:3.12-alpine

RUN apk add --no-cache bash curl openssl

WORKDIR /app

COPY humanize.sh /app/humanize.sh
COPY webui.py /app/webui.py

RUN chmod +x /app/humanize.sh /app/webui.py

ENV HUMANIZE_SCRIPT=/app/humanize.sh
ENV HUMANIZE_HOST=0.0.0.0
ENV HUMANIZE_PORT=8080
ENV HUMANIZE_TIMEOUT=90

EXPOSE 8080

CMD ["python3", "/app/webui.py"]
