# ── Multi-Stage Next.js Production Dockerfile ──

# Stage 1: Install dependencies
FROM node:20.18.0-alpine3.20 AS deps
RUN apk add --no-cache libc6-compat
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --legacy-peer-deps

# Stage 2: Build the application
FROM node:20.18.0-alpine3.20 AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .

ENV NEXT_TELEMETRY_DISABLED=1
ENV NODE_ENV=production

ARG NEXT_PUBLIC_SERVER_URL=http://localhost:8000
ARG NEXT_PUBLIC_CLIENT_URL=http://localhost:3000
ENV NEXT_PUBLIC_SERVER_URL=$NEXT_PUBLIC_SERVER_URL
ENV NEXT_PUBLIC_CLIENT_URL=$NEXT_PUBLIC_CLIENT_URL

RUN npm run build

# Stage 3: Production Runner
FROM node:20.18.0-alpine3.20 AS runner

LABEL org.opencontainers.image.title="Kultura Web UI" \
      org.opencontainers.image.description="Next.js 16 Web UI for Kultura AI Gateway with Thinking Traces, Multi-Provider Switching, and Real-time Energy Telemetry" \
      org.opencontainers.image.url="https://github.com/OMCHOKSI108/kultura" \
      org.opencontainers.image.source="https://github.com/OMCHOKSI108/kultura" \
      org.opencontainers.image.documentation="https://github.com/OMCHOKSI108/kultura/blob/main/README.md" \
      org.opencontainers.image.version="0.2.0" \
      org.opencontainers.image.vendor="Kultura AI" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.authors="Om Choksi <omchoksi99@gmail.com>" \
      org.opencontainers.image.base.name="node:20.18.0-alpine3.20"

WORKDIR /app

ENV NODE_ENV=production
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

RUN addgroup --system --gid 1001 nodejs && \
    adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static

USER nextjs
EXPOSE 3000

HEALTHCHECK --interval=20s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost:3000/ || exit 1

CMD ["node", "server.js"]
