.PHONY: help up down logs probe alerts test lint segmented flat clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-10s\033[0m %s\n",$$1,$$2}'

up: ## Build and start the whole lab
	docker compose up -d --build

down: ## Stop the lab
	docker compose down

logs: ## Follow the HMI and firewall logs
	docker compose logs -f hmi firewall

probe: ## Run the unauthorized-reachability probe from the IT zone
	docker compose exec attacker python probe.py

alerts: ## Show the latest Suricata alerts
	@tail -n 40 logs/suricata/fast.log 2>/dev/null || echo "no alerts yet"

segmented: ## Switch the firewall to segmented mode and restart it
	MODE=segmented docker compose up -d firewall

flat: ## Switch the firewall to flat (unsegmented) mode and restart it
	MODE=flat docker compose up -d firewall

test: ## Run the control-logic unit tests
	python3 -m pytest tests/ -q

lint: ## Lint the Python
	ruff check .

clean: ## Stop everything and remove volumes/logs
	docker compose down -v
	rm -f logs/suricata/eve.json logs/suricata/fast.log
