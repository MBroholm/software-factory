# These dependency layers are distributed once with package-dependencies.py.
# Runtime source is rebuilt by Compose, never copied from a running deployment.
FROM factory-dependency-runner:2e9958c318e5b7372476 AS dependencies
FROM docker.io/library/docker@sha256:858bb1e05af16840f5a55143c3e5e14073891fbc92f2c1f6f38dd9c5f2cca03c AS tools
# Shared locked dependencies, without source from the dependency release.
FROM dependencies AS runtime-base
USER 0:0
RUN rm -rf /opt/factory
COPY factory/containers/check-dependencies.py /opt/factory/check-dependencies.py
COPY factory/runner/requirements.lock /opt/factory/requirements.lock
RUN python /opt/factory/check-dependencies.py /opt/factory/requirements.lock && chmod -R a+rX,a-w /opt/factory
ENV PYTHONPATH=/opt/factory/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/factory
HEALTHCHECK NONE

FROM runtime-base AS source
# Copy source explicitly; never copy local inputs or the whole checkout.
COPY factory/runner/factory_runner/*.py /opt/factory/app/factory_runner/
COPY factory/runner/factory_runner/agent-result.json factory/runner/factory_runner/execution-contracts.json /opt/factory/app/factory_runner/
COPY factory/prompts/ /opt/factory/app/factory/prompts/
COPY factory/executor/*.py /opt/factory/app/factory/executor/
COPY factory/executor/execution-contracts.json factory/executor/native-agent-result.json /opt/factory/app/factory/executor/
COPY factory/gateway/*.py /opt/factory/app/factory/gateway/
COPY factory/setup/*.py /opt/factory/app/factory/setup/
COPY factory/scripts/*.cjs factory/scripts/*.json /opt/factory/scripts/
COPY factory/workflows/*.json /opt/factory/workflows/
COPY --from=tools /usr/local/bin/docker /usr/local/bin/docker
COPY --from=tools /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/lib/docker/cli-plugins/docker-compose
RUN chmod -R a+rX,a-w /opt/factory

FROM source AS initialize
ENTRYPOINT ["python","-m","factory.setup.bootstrap"]
CMD []

FROM source AS runner
HEALTHCHECK --interval=15s --timeout=3s --retries=3 CMD ["python","-m","factory_runner","health","--config","/run/factory/runner.toml"]
ENTRYPOINT ["python","-m","factory_runner"]
CMD ["serve","--config","/run/factory/runner.toml"]

# Gateway imports only its own modules; it needs no runner or Docker tooling.
FROM runtime-base AS gateway
COPY factory/gateway/*.py /opt/factory/app/factory/gateway/
RUN chmod -R a+rX,a-w /opt/factory
HEALTHCHECK --interval=15s --timeout=3s --retries=3 CMD ["python","-m","factory.gateway","--health-check"]
ENTRYPOINT ["python","-m","factory.gateway"]
CMD ["--config","/run/factory/gateway.toml"]

# Test source comes from the mounted checkout, never the trusted control image.
FROM runtime-base AS verifier
# Offline regression renders Compose config; no Engine socket is supplied.
COPY --from=tools /usr/local/bin/docker /usr/local/bin/docker
COPY --from=tools /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/lib/docker/cli-plugins/docker-compose
COPY factory/containers/supervisor.py /opt/factory/supervisor.py
COPY factory/verification/harness.py /opt/factory/harness.py
COPY factory/verification/regression.py /opt/factory/regression.py
RUN chmod -R a+rX,a-w /opt/factory
WORKDIR /workspace
ENTRYPOINT ["python","-I","/opt/factory/supervisor.py"]
CMD ["--context","/run/factory/job.json"]

FROM factory-dependency-agent:fe0e391f24834887140b AS agent
USER 0:0
COPY factory/containers/supervisor.py factory/containers/network_filter.py factory/containers/agent_launcher.py /opt/factory/
COPY factory/runner/schemas/agent-result.json /opt/factory/agent-result.json
RUN chmod -R a+rX,a-w /opt/factory
HEALTHCHECK NONE
ENTRYPOINT ["python","-I","/opt/factory/supervisor.py"]
CMD ["--context","/run/factory/job.json"]
