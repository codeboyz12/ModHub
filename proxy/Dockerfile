# Edge proxy image (SCRUM-14 T11, ADR 0003): Node builds the React app, Caddy serves it
# and forwards /api/* to the API. Build context is the repository root:
#   docker build -f proxy/Dockerfile .
FROM node:24 AS build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM caddy:2-alpine
COPY proxy/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
EXPOSE 8080
