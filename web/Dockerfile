# C-Quiz Web UI v2 — multi-stage image
# Stage 1: build the React client (Vite)
# Stage 2: run the WS<->TCP gateway which also serves the built client

FROM node:20-alpine AS client-build
WORKDIR /app/client
COPY client/package*.json ./
RUN npm ci --no-audit --no-fund
COPY client/ ./
RUN npm run build

FROM node:20-alpine
WORKDIR /app
COPY gateway/package*.json ./gateway/
RUN cd gateway && npm ci --no-audit --no-fund
COPY gateway/server.mjs ./gateway/
COPY --from=client-build /app/client/dist ./client/dist

ENV PORT=8080 \
    STATIC_DIR=/app/client/dist \
    QUIZ_SERVER_HOST=server \
    QUIZ_SERVER_PORT=5000
EXPOSE 8080
CMD ["node", "gateway/server.mjs"]
