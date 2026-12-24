# Stage 1: build the static files. They are the same for every processor type,
# so this stage always runs on the processor of the build machine, which is faster.
FROM --platform=$BUILDPLATFORM node:24.24.0-alpine AS build
WORKDIR /srv
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: serve them with nginx. This image runs as user 101, not root.
FROM nginxinc/nginx-unprivileged:1.30.6-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /srv/dist /usr/share/nginx/html
EXPOSE 8080
