FROM node:18-alpine

# OpenSSL 3 required by Prisma on Alpine
RUN apk add --no-cache openssl

WORKDIR /app

COPY package*.json ./
COPY prisma ./prisma/

RUN npm ci --only=production

# Generate Prisma client with correct binary target
RUN npx prisma generate

COPY . .

EXPOSE 5000

CMD ["npm", "start"]
