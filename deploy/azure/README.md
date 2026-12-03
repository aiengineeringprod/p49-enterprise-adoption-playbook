# Azure deployment skeleton (not deployed, not validated)

`main.bicep` declares the Azure shape for this service: a Container Apps environment with Log Analytics, an internal
API app, an external UI app, a user-assigned managed identity and a PostgreSQL 16 Flexible Server.

Status: **not deployed and not validated.** `az bicep build` and `az deployment group what-if` were not run.
Azure was not reachable from the build environment.

## Known gaps before real use
- `DATABASE_URL` and `AUTH_KEYS` are not yet wired into the API container. They must come from Key Vault references.
- The API uses password authentication to PostgreSQL. Managed-identity authentication would remove the password.
- No private networking, Key Vault, alert rules or Azure Monitor exporter.
- No Azure OpenAI resource is declared, because this service makes no model calls.
- The sample data is illustrative and is not loaded in deployed environments.
