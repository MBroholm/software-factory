FROM docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
COPY vendor/python/ /usr/local/lib/python3.12/site-packages/
COPY source/factory/executor/ /opt/factory/app/factory/executor/
ENV PYTHONPATH=/opt/factory/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/factory/app
USER 0:0
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD ["/usr/local/bin/python", "-m", "factory.executor", "--health-check"]
ENTRYPOINT ["/usr/local/bin/python", "-m", "factory.executor"]
CMD ["--config", "/run/factory/executor.json"]
