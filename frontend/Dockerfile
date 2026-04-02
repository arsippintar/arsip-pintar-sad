# Stage 1: Build aplikasi Vue
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

# Stage 2: Serve dengan Nginx
FROM nginx:alpine
# Hapus file default nginx
RUN rm -rf /usr/share/nginx/html/*
# Copy hasil build dari stage 1
COPY --from=builder /app/dist /usr/share/nginx/html
# Expose port 80 untuk Nginx
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]