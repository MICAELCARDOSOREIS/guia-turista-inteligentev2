FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html vite.config.js ./
COPY src/ src/
COPY public/ public/
RUN npm run build

FROM nginx:alpine
ENV PORT=8080
COPY --from=build /app/dist/ /usr/share/nginx/html/
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY runtime.js.template /etc/nginx/guia-runtime.js.template
EXPOSE 8080
CMD ["sh", "-ec", ": \"${VITE_API_URL:?VITE_API_URL obrigatoria}\"; export VITE_GOOGLE_CLIENT_ID=\"${VITE_GOOGLE_CLIENT_ID:-}\"; envsubst '$VITE_API_URL $VITE_GOOGLE_CLIENT_ID' < /etc/nginx/guia-runtime.js.template > /tmp/guia-runtime.js; exec nginx -g 'daemon off;'"]
