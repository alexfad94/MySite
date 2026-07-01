# Методичка: Установка окружения разработки

**Модуль:** 1  
**Тема:** Настройка среды  
**Тип ресурса:** методичка  
**Уровень:** начинающий

## Шаг 1: Python

1. Скачайте Python с [python.org](https://python.org)
2. При установке отметьте «Add Python to PATH»
3. Проверка: `python --version`

## Шаг 2: Виртуальное окружение

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
```

## Шаг 3: Зависимости проекта

```bash
pip install -r requirements.txt
```

## Поддержка

При ошибках установки обратитесь в техподдержку курса через LMS или напишите куратору в чате.
