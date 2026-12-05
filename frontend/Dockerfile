FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
# Render passes service environment variables as Docker build args. Next.js
# inlines NEXT_PUBLIC_* values during build, so declare it before next build.
ARG NEXT_PUBLIC_API_URL
RUN npm run build
EXPOSE 3000
CMD ["sh", "-c", "npm run start -- --hostname 0.0.0.0 --port ${PORT:-3000}"]
