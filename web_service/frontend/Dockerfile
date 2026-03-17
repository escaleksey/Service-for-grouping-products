FROM node:20-alpine AS builder

WORKDIR /app

COPY web_service/frontend/package.json /app/package.json
COPY web_service/frontend/package-lock.json /app/package-lock.json
RUN npm ci

COPY web_service/frontend /app
RUN npm run build

FROM nginx:1.27-alpine

COPY web_service/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80
