FROM mcr.microsoft.com/playwright:v1.49.1-noble
WORKDIR /tests
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY playwright.config.ts global-setup.ts tsconfig.json ./
COPY tests ./tests
CMD ["npm", "test"]
