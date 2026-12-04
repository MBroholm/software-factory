# Synthetic network fixtures only; the resulting image ID is recorded per run.
FROM docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
RUN apt-get update && apt-get install -y --no-install-recommends nftables && rm -rf /var/lib/apt/lists/*
COPY supervisor.py network_filter.py /opt/factory/
