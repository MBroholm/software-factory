FROM docker.io/library/node@sha256:a9f5f7c91a432850b2a8a7797adf5eadb6c733ceed61167806cee7ea7fbc29df AS node
FROM docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
COPY vendor/runner-debs/ /tmp/debs/
RUN test -n "$(ls /tmp/debs/*.deb)" && dpkg -i /tmp/debs/*.deb && rm -rf /tmp/debs
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY vendor/python/ /usr/local/lib/python3.12/site-packages/
COPY source/factory/prompts/ /opt/factory/app/factory/prompts/
COPY source/factory/executor/ /opt/factory/app/factory/executor/
COPY source/factory/setup/ /opt/factory/app/factory/setup/
COPY source/factory/runner/factory_runner/ /opt/factory/app/factory_runner/
COPY source/factory/scripts/ /opt/factory/scripts/
COPY source/factory/workflows/ /opt/factory/workflows/
RUN git --version && node --version && chmod -R a-w /opt/factory
ENV PYTHONPATH=/opt/factory/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/factory/app
USER 0:0
HEALTHCHECK --interval=15s --timeout=3s --retries=3 CMD ["/usr/local/bin/python", "-m", "factory_runner", "health", "--config", "/run/factory/runner.toml"]
ENTRYPOINT ["/usr/local/bin/python", "-m", "factory_runner"]
CMD ["serve", "--config", "/run/factory/runner.toml"]
