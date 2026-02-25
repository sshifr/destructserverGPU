FROM nvidia/cuda:12.1.1-cudnn8-runtime-ubuntu22.04

# Устанавливаем системные зависимости для OpenCV, Python и других библиотек
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    python3.10 \
    python3.10-venv \
    python3-pip \
    xz-utils \
    curl \
    ca-certificates \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    ffmpeg \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем Node.js отдельно для лучшей кэшируемости
# Используем retry для обработки временных сетевых ошибок
RUN for i in 1 2 3; do \
    curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && \
    apt-get install -y --no-install-recommends nodejs && \
    break || sleep 5; \
    done && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Проверяем версию Node.js и npm
RUN node --version && npm --version

WORKDIR /app

# Копируем package.json и устанавливаем Node.js зависимости
COPY package*.json ./
RUN npm install

# Копируем requirements.txt и устанавливаем Python зависимости
COPY requirements.txt .
# Обновляем pip/setuptools/wheel, иначе PEP517 сборки (например, openai-whisper) могут падать с pkg_resources
RUN python3 -m pip install --no-cache-dir --upgrade pip wheel "setuptools<70"

# Устанавливаем PyTorch + torchvision с поддержкой CUDA 12.1
RUN python3 -m pip install --no-cache-dir \
    torch==2.3.1+cu121 \
    torchvision==0.18.1+cu121 \
    -f https://download.pytorch.org/whl/cu121/torch_stable.html

# Устанавливаем остальные зависимости
RUN python3 -m pip install --no-cache-dir -r requirements.txt

# Устанавливаем openai-whisper отдельно без build isolation (иначе может падать с pkg_resources)
RUN python3 -m pip install --no-cache-dir --no-build-isolation "openai-whisper==20231117"

# Копируем остальные файлы
COPY . .

# Expose порт для backend
EXPOSE 3001

# Запускаем сервер
CMD ["npm", "start"]
