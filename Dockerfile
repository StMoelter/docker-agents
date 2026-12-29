FROM docker:29-cli@sha256:2357639ad1ea7d0194134bf3292622fd4e562483966ed674e5d7c945b5f3b28d AS docker-cli
FROM node:22-bookworm-slim@sha256:e9f565d32859f0cbfb52125eafe8be39390f24dac302dc3cdf566e8ba3ab21ee
RUN apt-get update && apt-get install -y --no-install-recommends bash ca-certificates curl git openssh-client ripgrep util-linux \
    && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends chromium fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
COPY mcp/package.json mcp/package-lock.json /opt/docker-agents/mcp/
RUN cd /opt/docker-agents/mcp && npm ci --omit=dev --ignore-scripts --no-audit --no-fund \
    && npm cache clean --force
COPY mcp/configuration.mjs /opt/docker-agents/mcp/configuration.mjs
COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker-cli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/
ARG OPENCODE_VERSION=2.6.4
RUN npm install --global --omit=dev "@opencode/cli@${OPENCODE_VERSION}" \
    && npm cache clean --force
COPY --chmod=755 entrypoint.sh /usr/local/bin/agent-entrypoint
COPY profile/agents/ /opt/docker-agents/profile/agents/
COPY profile/skills/ /opt/docker-agents/profile/skills/
COPY profile/AGENTS.md profile/default-model.json /opt/docker-agents/profile/
ADD profile/archify.tar.gz profile/superpowers.tar.gz /opt/docker-agents/profile/skills/
RUN chmod -R a+rX,a-w /opt/docker-agents/profile
COPY LICENSE /opt/docker-agents/LICENSE
ENV LANG=C.UTF-8 SHELL=/bin/bash
ENTRYPOINT ["/usr/local/bin/agent-entrypoint"]
CMD ["bash"]
