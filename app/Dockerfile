# The SilverCare website as a container. Build from this folder:
#   docker build -t silvercare app
# Only the website is packaged. The database address and the session key reach it
# as settings when it starts (SILVERCARE_SQL_SERVER, SILVERCARE_SQL_DATABASE,
# SILVERCARE_SQL_AUTH, SILVERCARE_SECRET_KEY); nothing secret is baked in.
FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Libraries the SQL driver (mssql-python) loads at run time on Debian.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libltdl7 libkrb5-3 libgssapi-krb5-2 \
    && rm -rf /var/lib/apt/lists/*

# A normal user, so a break-in does not get root inside the container.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin silvercare

WORKDIR /home/site/wwwroot
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY silvercare ./silvercare

USER silvercare
EXPOSE 8000

# Python is already here; the slim image has no curl.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=4)"]

# Two workers with four threads each, so one request waiting for a paused database
# does not stop /health or other visitors. The 30 second timeout is written out
# because the web code's waits (at most 19 seconds) are sized to fit under it.
CMD ["gunicorn", "--bind=0.0.0.0:8000", "--workers=2", "--threads=4", "--timeout=30", "silvercare:create_app()"]
