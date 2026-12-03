FROM docker.io/library/node@sha256:a9f5f7c91a432850b2a8a7797adf5eadb6c733ceed61167806cee7ea7fbc29df AS node
FROM docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY vendor/python/ /usr/local/lib/python3.12/site-packages/
COPY source/factory/verification/ /opt/factory/verification/
COPY source/factory/verification/harness.py /opt/factory/harness.py
COPY runtime/supervisor.py /opt/factory/supervisor.py
RUN chmod -R a-w /opt/factory
WORKDIR /workspace
USER 0:0
ENTRYPOINT ["/usr/local/bin/python", "-I", "/opt/factory/supervisor.py"]
CMD ["--context", "/run/factory/job.json"]
