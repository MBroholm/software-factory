FROM docker.io/library/node@sha256:a9f5f7c91a432850b2a8a7797adf5eadb6c733ceed61167806cee7ea7fbc29df AS node
FROM docker.io/library/python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e
COPY vendor/debs/ /tmp/debs/
RUN test -n "$(ls /tmp/debs/*.deb)" && dpkg -i /tmp/debs/*.deb && rm -rf /tmp/debs
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY vendor/python/ /usr/local/lib/python3.12/site-packages/
COPY vendor/codex/ /usr/local/bin/
COPY runtime/ /opt/factory/
RUN /usr/local/bin/codex --version && /usr/sbin/nft --version && chmod -R a-w /opt/factory
WORKDIR /workspace
USER 0:0
ENTRYPOINT ["/usr/local/bin/python", "-I", "/opt/factory/supervisor.py"]
CMD ["--context", "/run/factory/job.json"]
