# === ПОДГОТОВКА ===
apt update && apt upgrade -y
fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
apt install -y curl wget gnupg2 ca-certificates lsb-release ufw
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 443/tcp
ufw allow 80/tcp
ufw --force enable

# === DOCKER ===
curl -fsSL https://get.docker.com | sh

# === ПАНЕЛЬ ===
mkdir -p /opt/remnawave && cd /opt/remnawave
curl -o docker-compose.yml https://raw.githubusercontent.com/remnawave/backend/refs/heads/main/docker-compose-prod.yml
curl -o .env https://raw.githubusercontent.com/remnawave/backend/refs/heads/main/.env.sample

# Секреты
sed -i "s/^JWT_AUTH_SECRET=.*/JWT_AUTH_SECRET=$(openssl rand -hex 64)/" .env
sed -i "s/^JWT_API_TOKENS_SECRET=.*/JWT_API_TOKENS_SECRET=$(openssl rand -hex 64)/" .env
sed -i "s/^METRICS_PASS=.*/METRICS_PASS=$(openssl rand -hex 64)/" .env
sed -i "s/^WEBHOOK_SECRET_HEADER=.*/WEBHOOK_SECRET_HEADER=$(openssl rand -hex 64)/" .env

# Пароль PostgreSQL
pw=$(openssl rand -hex 24) && sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$pw/" .env && sed -i "s|\(postgresql://postgres:\)[^\@]*|\1$pw|" .env

# Домены
sed -i "s/^FRONT_END_DOMAIN=.*/FRONT_END_DOMAIN=proxy.mewmewvpn.online/" .env
sed -i "s|^SUB_PUBLIC_DOMAIN=.*|SUB_PUBLIC_DOMAIN=sub.mewmewvpn.online|" .env

# Telegram-уведомления
sed -i "s/^IS_TELEGRAM_NOTIFICATIONS_ENABLED=.*/IS_TELEGRAM_NOTIFICATIONS_ENABLED=true/" .env
sed -i "s/^TELEGRAM_BOT_TOKEN=.*/TELEGRAM_BOT_TOKEN=8695330736:AAGQvvxHcOajrZbsH-tss7vvDMwlaVxS2YQ/" .env
sed -i "s/^TELEGRAM_NOTIFY_USERS_CHAT_ID=.*/TELEGRAM_NOTIFY_USERS_CHAT_ID=367836221/" .env
sed -i "s/^TELEGRAM_NOTIFY_NODES_CHAT_ID=.*/TELEGRAM_NOTIFY_NODES_CHAT_ID=367836221/" .env
sed -i "s/^TELEGRAM_NOTIFY_CRM_CHAT_ID=.*/TELEGRAM_NOTIFY_CRM_CHAT_ID=367836221/" .env

# Запуск панели
docker compose up -d

# === CADDY ===
mkdir -p /opt/remnawave/caddy && cd /opt/remnawave/caddy

cat > Caddyfile << 'EOF'
https://proxy.mewmewvpn.online {
    reverse_proxy * http://remnawave:3000
}
:443 {
    tls internal
    respond 204
}
EOF

cat > docker-compose.yml << 'EOF'
services:
  caddy:
    image: caddy:2.9
    container_name: 'caddy'
    hostname: caddy
    restart: always
    ports:
      - '0.0.0.0:443:443'
      - '0.0.0.0:80:80'
    networks:
      - remnawave-network
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile
      - caddy-ssl-data:/data

networks:
  remnawave-network:
    name: remnawave-network
    driver: bridge
    external: true

volumes:
  caddy-ssl-data:
    driver: local
    external: false
    name: caddy-ssl-data
EOF

docker compose up -d

echo "=== БЛОК 1 ГОТОВ ==="
echo "Открой https://proxy.mewmewvpn.online в браузере"
echo "Зарегистрируйся — это будет суперадмин"
echo "Потом зайди в Remnawave Settings → API Tokens → создай токен"
echo "Скопируй токен и вставь в Блок 2 вместо ВСТАВЬ_ТОКЕН"

# === SUBSCRIPTION PAGE ===
mkdir -p /opt/remnawave/subscription && cd /opt/remnawave/subscription

cat > docker-compose.yml << 'EOF'
services:
  remnawave-subscription-page:
    image: remnawave/subscription-page:latest
    container_name: remnawave-subscription-page
    hostname: remnawave-subscription-page
    restart: always
    env_file:
      - .env
    ports:
      - '127.0.0.1:3010:3010'
    networks:
      - remnawave-network

networks:
  remnawave-network:
    driver: bridge
    external: true
EOF

cat > .env << 'EOF'
APP_PORT=3010
REMNAWAVE_PANEL_URL=http://remnawave:3000
REMNAWAVE_API_TOKEN=ВСТАВЬ_ТОКЕН
EOF

docker compose up -d

# Добавить sub домен в Caddy
cd /opt/remnawave/caddy

cat > Caddyfile << 'EOF'
https://proxy.mewmewvpn.online {
    reverse_proxy * http://remnawave:3000
}
https://sub.mewmewvpn.online {
    reverse_proxy * http://remnawave-subscription-page:3010
}
:443 {
    tls internal
    respond 204
}
EOF

docker compose down && docker compose up -d

echo "=== БЛОК 2 ГОТОВ ==="
echo "Проверь https://sub.mewmewvpn.online"
echo "Теперь зайди в панель → Nodes → Management → нажми +"
echo "Name: nl-main"
echo "Address: 77.110.103.87"
echo "Port: 2222"
echo "Создай ноду, потом нажми Copy docker-compose.yml"