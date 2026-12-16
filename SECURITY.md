# Security policy

## Reporting a vulnerability

Please **do not** open a public issue for security problems in Flap contracts, infrastructure or this repository.

Report privately through one of:

- GitHub → *Security* → *Report a vulnerability* (private advisory) on this repository;
- the Flap team on Telegram: <https://t.me/FlapOfficial> (ask for a private security contact).

Include affected contract addresses or files, impact, and reproduction steps (a Foundry fork test is ideal).
We aim to acknowledge reports within 72 hours.

## Scope

- Deployed Flap protocol and infrastructure contracts listed in [docs/contract-addresses.md](docs/contract-addresses.md).
- Code in this repository.

The contracts under `contracts/` are **reference examples**. Third-party vaults and launcher factories built from them are the
responsibility of their authors until they pass Flap's audit; unaudited factories are shown with a risk warning on Flap.

## Upgrade authority

Verified (low-risk) vaults and Pool Launch Launchers are beacon proxies whose only upgrade authority is the Flap Guardian
(addresses in the registry). Any other upgrade path is out of spec and should be reported.
