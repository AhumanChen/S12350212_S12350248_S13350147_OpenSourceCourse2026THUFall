FROM python:3.12.13-slim-bookworm

RUN apt-get update \
 && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# /opt/studio comes first in PATH, so "smt" means docker/smt, which calls the real one.
COPY docker/ /opt/studio/
RUN sed -i 's/\r$//' /opt/studio/* && chmod +x /opt/studio/*
ENV PATH="/opt/studio:${PATH}" \
    PYTHONPATH=/opt/studio \
    NUMBA_CACHE_DIR=/tmp/numba \
    PYTHONDONTWRITEBYTECODE=1

# The project folder belongs to the Windows user, so Git has to be told to trust it.
# The identity is a fallback for commits; "git config user.name" in the project wins.
RUN git config --system safe.directory /project \
 && git config --system user.name "Attractor Studio" \
 && git config --system user.email "studio@localhost"

WORKDIR /project
ENTRYPOINT ["entrypoint.sh"]
CMD ["bash"]
