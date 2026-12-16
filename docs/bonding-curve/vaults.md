# Customisation using a vault

Upstream: <https://docs.flap.sh/en/flap/v2/developers/bonding-curve/basic-and-mechanism/customization-using-vault>

| Concept | Definition |
|---|---|
| **Portal** | Entry point of the bonding-curve protocol. Launches standard and tax tokens and wires them into the curve lifecycle. |
| **Funds recipient** | For a tax token, the address that receives the marketing share (`mktBps`) of tax revenue. |
| **Vault** | A funds recipient that is a smart contract implementing the Vault interface. Its code decides what happens to the revenue. |
| **VaultPortal** | Built on top of Portal. Launches a tax token **and** creates its vault (through a Vault Factory) in one transaction. |

## Which entry point?

| Use `Portal` for | Use `VaultPortal` for |
|---|---|
| Standard (non-tax) tokens | Vault-backed tax tokens created by a Vault Factory |
| Tax tokens without a vault | |
| Tax tokens whose recipient is a custom, already-deployed vault | |

Any Vault Factory can be used with VaultPortal – it is permissionless. Factories that have not been
audited are shown with a risk warning (see [audit](build-vaults.md#6-audit-and-low-risk-badge)).

Pool Launch tokens use a different vault type, the Pool Launch Vault, attached through the Pool
Launch Portal ([details](../pool-launch/build.md#2-vault)).

Diagram: <https://docs.flap.sh/gitbook-files/assets/vault-vs-vaultportal.png> ·
Legacy concepts: <https://docs.flap.sh/en/flap/developers/vault-developers/flap-tax-vault>
