# WI Whetzy GitHub App — read-only credential setup

**State:** implementation prepared; account not configured; integration disabled.  
**Repository boundary:** `Neopram/whetzy` only.  
**Effective autonomy:** level 1 / observer-only.  
**Execution default:** no network call until a source read is explicitly invoked.

## Purpose

This procedure prepares a dedicated GitHub App installation credential for WI's narrow Whetzy source reader. It is not a general-purpose repository token and it does not grant WI access to Whetzy production APIs, databases, customer records, analytics or financial systems.

The implementation requests an installation token narrowed to one repository and exactly two permissions:
- Contents: read
- Metadata: read

The token response is checked for the exact `Neopram/whetzy` repository, exact permissions and expiry. Tokens are held in memory only, refreshed near expiry and not written to the credential vault. The response expiry check allows a documented 120-second clock-skew tolerance around the one-hour lifetime; the actual GitHub-issued token is still expected to expire after one hour.

GitHub documents that installation tokens can be restricted by repository and permissions and expire after one hour. Its staged 2026 token format may use `ghs_APPID_JWT`; WI does not assume a 40-character token. See [Generating an installation access token](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) and [REST API versions](https://docs.github.com/en/rest/about-the-rest-api/api-versions).

## 1. Create the GitHub App

In the GitHub account that owns `Neopram/whetzy`, open Settings → Developer settings → GitHub Apps → New GitHub App.

Use a private/internal app name such as `WI Whetzy Observer`.

Configure the app with:
- Repository permissions: **Contents — Read-only**.
- Repository permissions: **Metadata — Read-only** (GitHub requires metadata read for repository access).
- Every other repository permission: **No access**.
- Organization/user permissions: **No access**.
- Subscribe to no webhook events; disable the webhook unless a separately reviewed event design is added later.
- Install the app only on the `Neopram` account and select **Only select repositories → whetzy**.

Do not grant Actions, Workflows, Administration, Issues, Pull requests, Secrets, Deployments, Security events, Members, or write permissions. Do not select all repositories.

After creation, record the App **Client ID** (not the App ID) and the installation ID for the `Neopram/whetzy` installation. The client ID is the recommended JWT issuer claim in GitHub's current instructions.

Generate a private key and download the PEM to a temporary local folder on the Owner's Windows machine. Never paste the PEM, JWT, installation token or vault contents into chat, GitHub Issues, a commit, a PR or this repository.

## 2. Install the optional signing dependency

From a local WI checkout on Windows:

```powershell
python -m pip install -e ".[github-app]"
```

This installs the optional `cryptography` dependency used to sign App JWTs. It is not a requirement for the WI core or Mission Control.

## 3. Import the private key into the current-user DPAPI vault

Run from the repository root:

```powershell
.\scripts\import_wi_github_app_key.ps1 -PrivateKeyPath "C:\secure-temp\wi-whetzy-app.pem"
```

The importer:
- Restricts the source PEM file ACL to the current Windows user before reading it.
- Checks that the PEM contains an unencrypted RSA private key of at least 2048 bits.
- Reads the file locally and stores it in the dedicated `WindowsDPAPICredentialVault`.
- Verifies that the stored value can be decrypted by the same Windows user.
- Does not print the private key and does not add the key to Git.
- Restricts the vault directory and file to the current Windows user.

Default vault location:

`%LOCALAPPDATA%\WI\credentials\whetzy-github-app-vault.json`

The vault uses a DPAPI entropy/prefix domain distinct from WI's runtime-signing-key store. It is bound to the current Windows user profile and is not a portable backup. Keep the original PEM secure until a separately protected recovery copy/rotation policy is established; remove temporary copies securely afterwards.

To intentionally replace a stored key:

```powershell
.\scripts\import_wi_github_app_key.ps1 -PrivateKeyPath "C:\secure-temp\wi-whetzy-app-new.pem" -ReplaceExisting
```

Do not use the replacement switch for routine runs.

## 4. Configure the non-secret profile locally

Edit the local copy of `config/whetzy_github_app.json` only after the App has been created and installed.

Set:
- `app_client_id`: the GitHub App Client ID.
- `installation_id`: the installation ID for the `Neopram/whetzy` installation.
- `status`: `READY_TO_CONNECT`.
- `enabled`: `true`.

Keep the repository, requested repository, permissions, API version, vault implementation and secret ID exactly as checked in. Do not commit the local App configuration update unless a separate Owner-reviewed decision explicitly approves those non-secret identifiers being stored in the repository. Never place the PEM or installation token in JSON, environment files or Git.

The checked-in profile remains:
- `enabled: false`
- `status: NOT_CONFIGURED`
- `app_client_id: null`
- `installation_id: null`

That is intentional. It must not be changed in the default branch by this preparation task.

## 5. Runtime activation boundary

The provider is not auto-created at startup. RuntimeHost loading requires the explicit `whetzy_github_app_opt_in=True` argument, an enabled `READY_TO_CONNECT` profile and a Windows DPAPI vault. Constructing the provider does not call GitHub or issue a token.

The provider can issue an installation token only when an application caller explicitly invokes `get_read_only_credential(repository="Neopram/whetzy")`. The repository now includes one dedicated FGT-only `POST /api/whetzy/source-read` endpoint; it is not a general-purpose repository browser, agent capability or source-ingestion route. It accepts exactly one allowlisted file at an immutable commit SHA, creates a path-bound one-use grant with a five-minute expiry, verifies the FGT approval event, reads through the quarantining source adapter and revokes the grant. It returns 503 while the App/reader is not configured. A synthetic HTTP test exercises the route, but no real App installation or staging Whetzy read has occurred; real connectivity must still be proven before marking Whetzy CONNECTED.


### One-file Owner observation request

The endpoint accepts exactly three JSON fields. Use only a commit SHA already reviewed by the Owner:

```powershell
$Body = @{
  path = "backend/app/main.py"
  commit_sha = "<FULL_40_CHARACTER_COMMIT_SHA>"
  reason = "Review the backend entrypoint"
} | ConvertTo-Json

$Headers = @{ Authorization = "Bearer $env:WI_OWNER_TOKEN" }

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8765/api/whetzy/source-read" `
  -ContentType "application/json" `
  -Headers $Headers `
  -Body $Body
```

The example assumes that the Owner token has already been supplied to the current PowerShell process through a protected local mechanism. Do not paste it into a command literal, shell history, chat or source file. Do not export the response to a model or memory automatically; source is external, untrusted data and the API response marks `model_ingestion_allowed=false`.

The route creates a FGT-owned one-use grant bound to the exact normalized path hash, commit SHA, purpose and five-minute expiry. It revokes the grant after use. The route returns HTTP 503 before grant creation when the configured RuntimeHost reader/gateway is unavailable.

## 6. Stop, rotation and revocation

To stop future token issuance:
1. Set the local profile `enabled=false` and restart/stop the WI host.
2. Remove the App's installation from the `Neopram` account or suspend the App as appropriate.
3. Remove the named private-key entry from the local DPAPI vault when no longer needed, using an Owner-controlled local maintenance procedure.
4. Rotate the App key in GitHub and re-import it through the Windows script when a replacement is required.

The provider caches the token in memory only until near expiry. The explicit `clear_cached_credential()` method discards the in-memory token reference without a network call; the cache is also discarded when the provider/runtime process is stopped. This implementation does not add a remote token-revocation API call. Do not treat key deletion from the local vault as proof that an already-issued installation token has been remotely revoked.

## Current limitations

- No App has been created, installed or configured by this repository change.
- No PEM, App client ID, installation ID or token has been supplied or stored.
- No token was issued and no Whetzy API request was made.
- The provider and vault tests are authored, not executed.
- The Owner-invoked source-read route exists in source and is covered by authored synthetic tests; no real App installation or synthetic staging connection to Whetzy has occurred.
- Whetzy remains level 1 observer-only. Manifest writes, production, financial access and model ingestion remain disabled.
