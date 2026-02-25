# DestructServerGPU

Система анализа медиа-контента с использованием YOLO, DeepFace и аудио-анализа для обнаружения деструктивного контента.

Предназначена только для GPU

✅ Проверенный образ для GPU

```bash
docker pull nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04
 ```

Затем для теста GPU:

```bash
docker run --rm --gpus all nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04 nvidia-smi
 ```

## 🚀 Быстрый старт

### Предварительные требования

- **Docker** и **Docker Compose** установлены на вашей системе
- **Linux** (для работы с физическими камерами через `/dev/video0`)
- Минимум **8GB RAM** рекомендуется для работы с моделями машинного обучения

### Запуск проекта

1. **Клонируйте репозиторий** (если используете git):

   ```bash
   git clone <repository-url>
   cd destructserver
   ```

2. **Запустите все сервисы**:

   ```bash
   docker compose up --build
   ```

   Эта команда:
   - Соберёт образы для frontend и backend
   - Установит все зависимости
   - Запустит все контейнеры

3. **Откройте в браузере**:
   - по HTTP: `http://localhost`
   - по HTTPS: `https://localhost` (при первом запуске nginx сам создаёт самоподписанный сертификат в `./certs`; браузер покажет предупреждение — выберите «Дополнительно» → «Перейти на сайт»)

   С других устройств в сети открывайте **https://IP_СЕРВЕРА** (например `https://192.168.1.70`) — тогда камера будет доступна.

### Остановка проекта

**Остановить все контейнеры**:

```bash
docker compose down
```

**Остановить и удалить volumes** (очистка данных):

```bash
docker compose down -v
```

## 📋 Управление сервисами

### Запуск отдельных сервисов

```bash
# Только frontend
docker compose up frontend

# Только backend
docker compose up backend

# Только nginx
docker compose up nginx
```

### Перезапуск сервисов

```bash
# Перезапустить все сервисы
docker compose restart

# Перезапустить конкретный сервис
docker compose restart backend
docker compose restart frontend
docker compose restart nginx
```

### Просмотр логов

```bash
# Логи всех сервисов
docker compose logs -f

# Логи конкретного сервиса
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f nginx

# Последние 100 строк логов
docker compose logs --tail=100 backend
```

### Пересборка после изменений

```bash
# Пересобрать все образы
docker compose up --build

# Пересобрать конкретный сервис
docker compose up --build backend
docker compose up --build frontend
```

## 🏗️ Архитектура проекта

```
destructserver/
├── destruct-frontend/     # React приложение
│   ├── src/
│   ├── public/
│   └── Dockerfile
├── destruct-server/        # Node.js + Python backend
│   ├── yolo11/            # YOLO модели и скрипты
│   ├── audio/             # Аудио-анализ
│   ├── server.js          # Express сервер
│   └── Dockerfile
├── nginx.conf             # Конфигурация Nginx
├── docker-compose.yml     # Docker Compose конфигурация
└── README.md             # Этот файл
```

## 🌐 Доступные эндпоинты

После запуска проект доступен через Nginx на портах **80** (HTTP) и **443** (HTTPS):

- **Frontend**: `http://localhost` или `https://localhost`
- **Backend API**: `http://localhost/api/...` или `https://localhost/api/...`
- **WebSocket (камера)**: `ws://localhost/api/ws/camera` или `wss://localhost/api/ws/camera`
- **Статические файлы**:
  - `http://localhost/uploads/...` - загруженные файлы
  - `http://localhost/result/...` - результаты анализа

## 🔧 Конфигурация

### Порты

- **80** - Nginx HTTP
- **443** - Nginx HTTPS (для доступа к камере с других устройств)
- **3000** - React dev server (прямой доступ, не рекомендуется)
- **3001** - Backend API (прямой доступ, не рекомендуется)

### Переменные окружения

**Frontend** (`destruct-frontend`):

- `CHOKIDAR_USEPOLLING=true` - для hot reload в Docker
- `HOST=0.0.0.0` - слушать на всех интерфейсах
- `REACT_APP_API_URL=http://localhost/api` - URL API

**Backend** (`destruct-server`):

- `PORT=3001` - порт сервера
- `HOST=0.0.0.0` - слушать на всех интерфейсах
- `NODE_ENV=development` - режим разработки

### Доступ к физической камере (Linux)

В `docker-compose.yml` уже настроен доступ к `/dev/video0`:

```yaml
devices:
  - "/dev/video0:/dev/video0"
privileged: true
```

**Важно**: Это работает только на **Linux**. На macOS физические камеры недоступны через Docker.

### Доступ к камере с других устройств (телефон, планшет)

В nginx включён **HTTPS** с самоподписанным сертификатом. При первом запуске сертификат создаётся автоматически в каталоге `./certs`. Открывайте сайт с телефона/планшета по **https://IP_СЕРВЕРА** (например `https://192.168.1.70`) — камера будет доступна. Браузер покажет предупреждение о сертификате — выберите «Дополнительно» → «Перейти на сайт». Если нужен ваш IP в сертификате (чтобы уменьшить предупреждения), пересоздайте сертификат: `./scripts/gen-certs.sh 192.168.1.70`, затем `docker compose restart nginx`.

## 📦 Структура сервисов

### Frontend (React)

- **Контейнер**: `destruct-frontend`
- **Порт**: 3000
- **Hot reload**: Включен (изменения в `src/` применяются автоматически)

### Backend (Node.js + Python)

- **Контейнер**: `destruct-backend`
- **Порт**: 3001
- **Python**: 3.9.6
- **Node.js**: 22.13.1
- **Модели**: YOLO, DeepFace, Whisper

### Nginx

- **Контейнер**: `destruct-nginx`
- **Порт**: 80
- **Роль**: Reverse proxy для frontend и backend

## 🐛 Решение проблем

### Проблема: Порты заняты

Если порты 80, 3000 или 3001 заняты:

```bash
# Проверить, что использует порт
lsof -i :80
lsof -i :3000
lsof -i :3001

# Остановить процесс или изменить порты в docker-compose.yml
```

### Проблема: Контейнеры не запускаются

```bash
# Проверить логи
docker compose logs

# Пересобрать образы
docker compose down
docker compose up --build
```

### Проблема: Модели не загружаются

Убедитесь, что модели находятся в:

```
destruct-server/yolo11/models/
├── all.pt
└── violence.pt
```

### Проблема: Hot reload не работает

Убедитесь, что:

- `CHOKIDAR_USEPOLLING=true` установлен в docker-compose.yml
- Volumes правильно смонтированы
- Файлы не игнорируются в `.dockerignore`

## 🧹 Очистка

### Удалить все контейнеры и volumes

```bash
docker compose down -v
```

### Удалить образы

```bash
docker compose down --rmi all
```

### Полная очистка (контейнеры, volumes, образы, сети)

```bash
docker compose down -v --rmi all
```

### Очистить неиспользуемые ресурсы Docker

```bash
docker system prune -a
```

## 📝 Полезные команды

### Войти в контейнер

```bash
# Backend
docker exec -it destruct-backend bash

# Frontend
docker exec -it destruct-frontend sh
```

### Проверить статус контейнеров

```bash
docker compose ps
```

### Просмотреть использование ресурсов

```bash
docker stats
```
