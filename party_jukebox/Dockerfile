ARG BUILD_FROM
FROM ${BUILD_FROM}
# openssl: Helfer für die verschlüsselte Verbindung zur Hue Bridge (siehe app/huestream.py)
RUN apk add --no-cache python3 py3-aiohttp openssl ca-certificates
COPY app /app
COPY www /app/www
CMD ["python3", "-u", "/app/server.py"]
