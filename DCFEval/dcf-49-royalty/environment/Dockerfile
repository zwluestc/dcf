ARG DCF_BASE=debian:12-slim
FROM ${DCF_BASE}
RUN set -eu; \
    if command -v soffice >/dev/null && /usr/bin/python3 -c 'import openpyxl'; then exit 0; fi; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
      cp /etc/apt/sources.list.d/debian.sources /tmp/debian.sources.bak; \
      sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources; \
      if ! apt-get -o Acquire::Retries=2 -o Acquire::http::Timeout=15 update; then \
        mv /tmp/debian.sources.bak /etc/apt/sources.list.d/debian.sources; \
        apt-get -o Acquire::Retries=2 update; \
      fi; \
      rm -f /tmp/debian.sources.bak; \
    else \
      apt-get -o Acquire::Retries=2 update; \
    fi; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      bash python3 python3-openpyxl libreoffice-calc ca-certificates && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /work
COPY data /work/data
COPY mentor_memos /opt/mentor_memos
COPY dcf_gate.py /usr/local/bin/dcf_gate
RUN useradd -m -s /bin/bash analyst && mkdir -p /work/deliverables /logs/agent /logs/verifier && \
    chmod 1777 /work && chmod 700 /opt/mentor_memos && chmod 755 /usr/local/bin/dcf_gate && \
    chown -R analyst:analyst /logs
ENTRYPOINT ["/usr/local/bin/dcf_gate", "--start"]
CMD ["sleep", "infinity"]
