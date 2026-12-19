ARG BUILD_FROM
FROM ${BUILD_FROM}
RUN apk add --no-cache python3
COPY run.py inner.py /app/
CMD ["python3", "-u", "/app/run.py"]
