# YouTube Faceless Automation — dashboard image
# Build:  docker build -t yfa-dashboard .
# Run:    docker run -p 10000:10000 -e YFA_DASHBOARD_PASSWORD=... yfa-dashboard
# No secrets are baked into this image. Set YFA_DASHBOARD_PASSWORD at
# runtime (Render dashboard / docker -e). YouTube OAuth files
# (client_secret.json / token.json) are NOT copied: mount them at runtime
# or run the publish step from a machine that already has them.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# ffmpeg is required by the build/verify pipeline (ffprobe for durations).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app

# Light requirements for the standalone system (built in parallel at
# standalone/requirements-standalone.txt). The dashboard itself needs
# only the Python standard library.
RUN pip install --no-cache-dir -r standalone/requirements-standalone.txt

EXPOSE 10000
CMD ["python", "web/app.py"]
