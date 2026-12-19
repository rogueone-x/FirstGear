FROM node:26-slim
WORKDIR /app
RUN chown node:node /app
USER node
COPY --chown=node:node package.json package-lock.json ./
# npm can report success after a native optional dependency failed to download.
# Verify the tools, retry with the download cache, and never ship a broken install.
RUN for attempt in 1 2 3; do \
      if npm ci --include=dev --include=optional \
        && node --input-type=module -e 'await import("rolldown")' \
        && ./node_modules/.bin/tsc --version \
        && ./node_modules/.bin/oxlint --version; then \
        exit 0; \
      fi; \
      echo "Frontend dependency installation failed verification (attempt $attempt/3)." >&2; \
    done; \
    exit 1
COPY --chown=node:node . .
CMD ["npm", "run", "dev", "--", "--host"]
