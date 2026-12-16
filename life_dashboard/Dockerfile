FROM public.ecr.aws/docker/library/alpine:3.20
RUN apk add --no-cache python3 tzdata
COPY app /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["python3", "/app/server.py"]
