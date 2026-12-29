.PHONY: help env up down logs shell migrate test lint

# Показать список доступных команд
help:
	@echo "Доступные команды:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

# Активировать виртуальное окружение Poetry (в текущей оболочке)
env: ## Активировать Poetry-окружение
	@echo "Запусти вручную: eval $$(poetry env activate)"

# Поднять контейнеры в фоне
up: ## Запустить docker compose в фоне
	docker compose up -d

# Остановить контейнеры
down: ## Остановить и удалить контейнеры
	docker compose down

# Запустить сервер
run: ## Запустить сервер при запущенной БД в compose
	python3 manage.py runserver

# Логи (следить)
logs: ## Показать логи контейнеров
	docker compose logs -f

# Применить миграции
migrate: ## Применить миграции Django
	python3 manage.py migrate

# Проверить код
lint: ## Запустить линтер с авто-исправлениями
	ruff check --fix .
	ruff format .

# Запустить тесты
test: ## Запустить pytest-тесты
	pytest