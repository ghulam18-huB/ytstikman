FROM node:22-bookworm-slim AS node

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    REMOTION_CLI_PATH=/app/remotion/node_modules/.bin/remotion \
    REMOTION_PROJECT_DIR=/app/remotion \
    REMOTION_BROWSER_EXECUTABLE=/app/remotion/node_modules/.remotion/chrome-headless-shell/linux64/chrome-headless-shell-linux64/chrome-headless-shell \
    REMOTION_SYSTEM_CHROMIUM_MARKER=/app/remotion/.system-chromium

COPY --from=node /usr/local/bin/ /usr/local/bin/
COPY --from=node /usr/local/lib/node_modules/ /usr/local/lib/node_modules/

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        ffmpeg \
        fonts-dejavu-core \
        git \
        libasound2 \
        libatk-bridge2.0-0 \
        libatk1.0-0 \
        libatspi2.0-0 \
        libcups2 \
        libdrm2 \
        libgbm1 \
        libnss3 \
        libx11-xcb1 \
        libxcb1 \
        libxcomposite1 \
        libxdamage1 \
        libxfixes3 \
        libxkbcommon0 \
        libxrandr2 \
        libxres1 \
        libxshmfence1 \
        libxss1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY remotion/package.json remotion/package-lock.json ./remotion/
RUN cd remotion \
    && npm ci \
    && if npx remotion browser ensure; then \
         :; \
       else \
         echo "Remotion browser download failed; installing system Chromium." \
         && apt-get update \
         && apt-get install -y --no-install-recommends chromium \
         && mkdir -p node_modules/.remotion/chrome-headless-shell/linux64/chrome-headless-shell-linux64 \
         && ln -sf /usr/bin/chromium node_modules/.remotion/chrome-headless-shell/linux64/chrome-headless-shell-linux64/chrome-headless-shell \
         && touch .system-chromium \
         && rm -rf /var/lib/apt/lists/*; \
       fi \
    && test -x node_modules/.remotion/chrome-headless-shell/linux64/chrome-headless-shell-linux64/chrome-headless-shell \
    && npm cache clean --force

COPY . .

CMD ["python", "creator.py"]
