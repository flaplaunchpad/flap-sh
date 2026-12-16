# Contributing

Thanks for helping improve Flap's developer tooling.

## Ground rules

- One topic per pull request. Keep changes inside the package they concern.
- Conventional commit prefixes, scoped by package: `feat(pool-launch-example): …`, `fix(vault-component-template): …`,
  `docs: …`, `chore(deployments): …`.
- Run `make check` and the tests of the package you touched before opening a PR.
- Never commit secrets: RPC keys go in `.env` files (git-ignored).

## Packages

| Path | Tooling | Before pushing |
|---|---|---|
| `contracts/*` | Foundry (solc 0.8.26) | `forge build && forge test && forge fmt --check` |
| `apps/vault-component-template` | Node ≥ 22, Yarn 1 | `yarn lint && yarn typecheck` + relevant `yarn test:*`; see its own `AGENTS.md` |
| `skills/*` | Markdown | keep `SKILL.md` front-matter valid and references linked |
| `deployments/` | `tools/` | edit `addresses.json` only, then `make addresses` |
| `docs/` | Markdown | `make check-docs`; link to the upstream page you summarise |

## Contract addresses

`deployments/addresses.json` is the only place to add or change an address. Include the source (docs page or
verified explorer link) in the PR. Run `make addresses` and commit the regenerated files – CI fails otherwise.

## Upstream repositories

Packages are mirrored from the original `flap-sh` repositories with full history. Use `scripts/sync-upstream.sh` to pull upstream
changes. When a change here should also land upstream, open the PR there too (or extract it with `git subtree split --prefix <path>`).

## Vaults, Launchers and audits

New vault or launcher factories follow the specs in [docs/bonding-curve/build-vaults.md](docs/bonding-curve/build-vaults.md)
and [docs/pool-launch/build.md](docs/pool-launch/build.md). Run the `flap-vault-spec-checker` skill and include fork tests.
Contact the Flap team to schedule an audit.
