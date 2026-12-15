# syntax=docker/dockerfile:1
FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS wheels
COPY requirements-legacy.txt /tmp/requirements-legacy.txt
RUN python -m pip download --only-binary=:all: --no-deps --require-hashes \
    --dest /wheels -r /tmp/requirements-legacy.txt

FROM ubuntu:16.04@sha256:a3785f78ab8547ae2710c89e627783cfa7ee7824d3468cae6835c9f4eae23ff7
ENV LC_ALL=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/opt/cineinfo \
    DJANGO_SETTINGS_MODULE=cineinfo.settings

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        python3.5=3.5.2-2ubuntu0~16.04.13 \
        apache2=2.4.18-2ubuntu3.17 \
        libapache2-mod-wsgi-py3=4.3.0-1.1ubuntu1 \
        libsqlite3-0=3.11.0-1ubuntu1.5 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-legacy.txt /tmp/requirements-legacy.txt
RUN --mount=type=bind,from=wheels,source=/wheels,target=/wheels \
    PYTHONPATH=/wheels/pip-19.1.1-py2.py3-none-any.whl \
    python3.5 -m pip install --no-index --find-links=/wheels --no-compile \
        --no-deps --require-hashes --target=/opt/cineinfo -r /tmp/requirements-legacy.txt \
    && python3.5 -m pip check

WORKDIR /app
COPY manage.py /app/
COPY cineinfo/*.py /app/cineinfo/
COPY static /app/static
COPY ops/db_state.py /app/ops/
COPY docker/apache.conf /etc/apache2/sites-available/cineinfo.conf
COPY docker/entrypoint.sh /usr/local/bin/cineinfo-entrypoint
RUN install -d -o www-data -g www-data -m 0750 /srv/cineinfo/data /srv/cineinfo/media \
    && a2dissite 000-default \
    && a2ensite cineinfo \
    && a2enmod wsgi \
    && printf 'Listen 8080\nServerName localhost\n' > /etc/apache2/ports.conf \
    && ln -sf /dev/stderr /var/log/apache2/error.log \
    && chmod 0755 /usr/local/bin/cineinfo-entrypoint \
    && apache2ctl configtest

EXPOSE 8080
STOPSIGNAL SIGWINCH
CMD ["/usr/local/bin/cineinfo-entrypoint"]
