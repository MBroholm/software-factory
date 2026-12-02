FROM docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
COPY vendor/python/ /usr/local/lib/python3.12/site-packages/
COPY source/factory/gateway/ /opt/factory/app/factory/gateway/
ENV PYTHONPATH=/opt/factory/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/factory/app
USER 0:0
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD ["/usr/local/bin/python", "-m", "factory.gateway", "--health-check"]
ENTRYPOINT ["/usr/local/bin/python", "-m", "factory.gateway"]
CMD ["--config", "/run/factory/gateway.toml"]
