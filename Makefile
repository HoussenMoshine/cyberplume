# CyberPlume — raccourcis locaux (venv et node_modules déjà installés).
PYTHON := venv/bin/python
UVICORN := venv/bin/uvicorn
FRONTEND := npm --prefix frontend

.PHONY: help test lint build backend frontend

help: ## Affiche les cibles disponibles
	@grep -E '^[a-z-]+:.*##' Makefile | awk 'BEGIN{FS=":.*##"} {printf "  %-10s %s\n", $$1, $$2}'

test: ## Tests backend pytest (hors-ligne)
	$(PYTHON) -m pytest backend/tests -q

lint: ## Lint frontend ESLint
	$(FRONTEND) run lint

build: ## Build production du frontend
	$(FRONTEND) run build

backend: ## Lance le backend sur 127.0.0.1:8080
	$(UVICORN) backend.main:app --host 127.0.0.1 --port 8080

frontend: ## Lance le frontend Vite (5173)
	$(FRONTEND) run dev
