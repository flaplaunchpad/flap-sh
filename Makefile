SHELL := /bin/bash
FOUNDRY_PKGS := contracts/vault-example contracts/pool-launch-example examples
UI := apps/vault-component-template

.PHONY: help bootstrap build test fmt fmt-check addresses check check-addresses check-docs check-ui clean sync

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

bootstrap: ## Init submodules and install node dependencies
	git submodule update --init --recursive
	cd tools && npm ci
	cd $(UI) && yarn install --frozen-lockfile

build: ## Compile all Foundry packages
	@for p in $(FOUNDRY_PKGS); do echo "==> forge build $$p"; (cd $$p && forge build) || exit 1; done

test: ## Run Foundry tests of all packages
	@for p in $(FOUNDRY_PKGS); do echo "==> forge test $$p"; (cd $$p && forge test) || exit 1; done

fmt: ## Format Solidity sources
	@for p in $(FOUNDRY_PKGS); do (cd $$p && forge fmt); done

fmt-check: ## Check Solidity formatting
	@for p in $(FOUNDRY_PKGS); do (cd $$p && forge fmt --check) || exit 1; done

addresses: ## Regenerate address bindings and docs/contract-addresses.md
	cd tools && node gen-addresses.mjs

check-addresses: ## Validate the address registry and generated files
	cd tools && node check-addresses.mjs && node gen-addresses.mjs
	git diff --exit-code -- deployments/generated docs/contract-addresses.md

check-docs: ## Check relative links in docs
	cd tools && node check-doc-links.mjs

check-ui: ## Lint + typecheck the UI template
	cd $(UI) && yarn lint && yarn typecheck

check: check-addresses check-docs check-ui ## Run all repository checks

sync: ## Pull new upstream commits into every package
	scripts/sync-upstream.sh

clean: ## Remove build outputs
	@for p in $(FOUNDRY_PKGS); do rm -rf $$p/out $$p/cache; done
	rm -rf $(UI)/.next
