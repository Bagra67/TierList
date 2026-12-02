# Authentication

How users create an account and sign in to TierList: what the user sees, how it works technically, and where it lives in the code.

## 1. Functional overview

### What a user can do

| Action                     | Where                                                                                                                                                         | Result                                                                                                                                                                                                                                                              |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Create an account          | `/register`: display name, email, password                                                                                                                    | The account is created and the user is signed in immediately. An email with a confirmation link is sent.                                                                                                                                                            |
| Confirm the email address  | link received by email (`/verify-email?token=…`), then "Confirmer mon adresse"                                                                                | The address is confirmed. Until then, a banner on the home page offers to send the email again, as does the editor when the user tries to make a template public.                                                                                                   |
| Reset a forgotten password | "Mot de passe oublié ?" link on `/login` → `/forgot-password` (email), then the link received by email (`/reset-password?token=…`)                            | The password is replaced and **every session is closed**; the user signs in with the new password. An account created with Google can set a password this way.                                                                                                      |
| Sign in                    | `/login`: email, password                                                                                                                                     | The user is signed in and sent back to the page they wanted to open (home page by default).                                                                                                                                                                         |
| Sign in with Google        | "Continuer avec Google" link on `/login` or `/register`                                                                                                       | The first time, the account is created (or linked to the existing account with the same email, see the linking rules); then the user is signed in.                                                                                                                  |
| Stay signed in             | automatic                                                                                                                                                     | Reloading the page or coming back later (up to 30 days of inactivity) does not ask for the password again.                                                                                                                                                          |
| Sign out                   | "Se déconnecter" button in the header of every page                                                                                                           | The session is closed on the server: it cannot be reused, even by someone who copied it. A session that ends otherwise (expired, signed out in another tab, account deleted elsewhere) also brings the interface back to the signed-out state at the next API call. |
| Download my data           | "Télécharger mes données" button in the settings panel                                                                                                        | A JSON file with the account, its templates, its rooms and its closed games is saved (`tierlist-donnees-YYYY-MM-DD.json`). A second download within a minute is refused with the time to retry.                                                                     |
| Delete the account         | "Supprimer mon compte" button in the settings panel (gear of the header), then the password (or, for an account created with Google, a recent Google sign-in) | The account and all its sessions are erased permanently; the user is sent to `/login`.                                                                                                                                                                              |

Every other page requires a session: without one, the user is redirected to `/login`.

### Rules

- **Email**: must be a valid address; it is unique and **case-insensitive** (`Alice@Example.com` and `alice@example.com` are the same account). It is stored in lowercase.
- **Password**: at least `PASSWORD_MIN_LENGTH` characters (8 by default, a server setting), at most 128. There is no other composition rule: length matters more than character classes. A password that is too short gets a `422` whose message states the minimum, e.g. `Le mot de passe doit contenir au moins 8 caractères`, shown under the field.
- **Display name**: 1 to 50 characters, surrounding spaces removed.
- **Email confirmation**: not required to use the application (the user is signed in right after registering); the link is valid `EMAIL_VERIFICATION_TTL_HOURS` (24 h by default) and can be sent again at most once every `EMAIL_COOLDOWN_SECONDS` (60 s by default). Making a template public requires a confirmed address ([templates guide](templates.md#28-visibility)).
- **Password reset**: the answer is the same whether an account uses the address or not; the link is valid `PASSWORD_RESET_TTL_MINUTES` (30 min by default), **works only once**, and can be asked at most once every `EMAIL_COOLDOWN_SECONDS`.
- **Google**: an account created with Google has no password and signs in with Google only. Its display name comes from the Google profile. Google is used only when it reports the email as **verified**; an account created with Google has a confirmed address.

### Messages

The API returns an error **code** (see [the error format](../../backend/README.md#12-error-format)); the frontend displays the message matching that code, in the interface language. The messages below are the French ones; the English ones are in `frontend/src/i18n/locales/en.ts`.

| Situation                                                                                                    | HTTP | API code                                                   | Message shown                                                                                                                     |
| ------------------------------------------------------------------------------------------------------------ | ---- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Email already used                                                                                           | 409  | `email_already_registered`                                 | `Cet email est déjà utilisé`                                                                                                      |
| Wrong email **or** wrong password                                                                            | 401  | `invalid_credentials`                                      | `Email ou mot de passe incorrect` (same message in both cases)                                                                    |
| Correct password, but the account is banned permanently                                                      | 403  | `account_banned` (`params.reason`)                         | `Ce compte est banni définitivement : {reason}.`                                                                                  |
| Correct password, but the account is banned until a date                                                     | 403  | `account_banned_until` (`params.reason`, `params.ends_at`) | `Ce compte est banni jusqu'au {ends_at} : {reason}.`, the date in the interface language                                          |
| Invalid field                                                                                                | 422  | field `code` (e.g. `password_too_short`)                   | Message next to the field (e.g. password too short)                                                                               |
| Session expired or revoked                                                                                   | 401  | `session_expired`                                          | The user is sent back to `/login`                                                                                                 |
| Wrong password when deleting the account                                                                     | 403  | `incorrect_password`                                       | `Mot de passe incorrect` (the dialog stays open)                                                                                  |
| Google account: last sign-in older than `RECENT_AUTHENTICATION_MAX_AGE_MINUTES` (5 by default) when deleting | 403  | `reauthentication_required`                                | `Reconnectez-vous avec Google pour confirmer la suppression`, with a "Se reconnecter avec Google" link                            |
| Google sign-in cancelled                                                                                     | —    | `?error=google_cancelled`                                  | `Connexion avec Google annulée.` on `/login`                                                                                      |
| Google email not verified                                                                                    | —    | `?error=google_email_not_verified`                         | `Votre adresse Google n'est pas vérifiée : elle ne peut pas servir à vous connecter.`                                             |
| Google not configured on the server                                                                          | —    | `?error=google_unavailable`                                | `La connexion avec Google n'est pas disponible pour le moment.`                                                                   |
| Any other Google failure                                                                                     | —    | `?error=google_failed`                                     | `La connexion avec Google a échoué, veuillez réessayer.`                                                                          |
| Google sign-in of a banned account                                                                           | —    | `?error=google_account_banned`                             | The reason and the end, as for a password sign-in (below); without them, `Ce compte est banni. Écrivez-nous pour en savoir plus.` |
| Invalid or expired link (email confirmation or password reset), or reset link already used                   | 400  | `invalid_token`                                            | `Ce lien est invalide ou a expiré.`                                                                                               |
| Moderation route called by an account that is not a super admin                                              | 403  | `super_admin_required`                                     | `Seul un super admin peut faire cela.`                                                                                            |

### Not available yet

- Other identity providers than Google.

## 2. Technical design

### Two tokens

| Token             | Format                                   | Lifetime                                                | Stored by the browser              | Sent                                                      |
| ----------------- | ---------------------------------------- | ------------------------------------------------------- | ---------------------------------- | --------------------------------------------------------- |
| **Access token**  | JWT signed with HS256 (`JWT_SECRET_KEY`) | 15 min (`ACCESS_TOKEN_TTL_MINUTES`)                     | In JavaScript memory only          | `Authorization: Bearer <token>` header, on every API call |
| **Refresh token** | Random opaque string (256 bits)          | 30 days (`REFRESH_TOKEN_TTL_DAYS`), renewed on each use | `refresh_token` cookie, `HttpOnly` | Automatically by the browser, only to `/api/auth/*`       |

Why this split:

- The **access token** is checked by its signature and expiry, then against the user loaded for the request: its `token_version` claim must equal `users.token_version`. Sign-out, a password reset and a Google takeover increment that counter, which refuses **every access token already issued** for the account at once. The account's other devices get a `401`, refresh their session (if their refresh token is still valid) and go on. It is never written to `localStorage`, which any injected script could read.
- The **refresh token** cannot be read by JavaScript (`HttpOnly`) and is stored server-side **as a SHA-256 hash only**. Because it lives in the database, it can be **revoked**: sign-out and theft detection work immediately, which a JWT alone cannot do.

Access token claims: `sub` (user id), `type` (`access`), `iat`, `exp`, `auth_time` (time of the original sign-in, kept across refreshes, used to require a recent sign-in for sensitive actions), `token_version` (`users.token_version` when issued). A token without `token_version` (issued before it existed) is refused: the frontend refreshes the session.

### Refresh token rotation and theft detection

Each sign-in starts a **family** of refresh tokens. Each refresh **revokes** the token used and issues a new one in the same family. If a token that was already replaced is presented again, someone else holds a copy: the whole family is revoked, which signs out both the thief and the user.

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API (/auth)
    participant D as Database
    B->>A: POST /auth/login {email, password}
    A->>D: user + Argon2id check
    A->>D: insert refresh token R1 (family F)
    A-->>B: 200 {access_token} + cookie R1
    Note over B: 15 min later, the access token expires
    B->>A: GET /auth/me (expired token)
    A-->>B: 401
    B->>A: POST /auth/refresh (cookie R1)
    A->>D: revoke R1, insert R2 (family F)
    A-->>B: 200 {access_token} + cookie R2
    B->>A: GET /auth/me (new token), retried automatically
    A-->>B: 200 {user}
    Note over A,D: If R1 is presented again later
    A->>D: R1 already revoked → revoke all of family F
    A-->>B: 401, cookie cleared
```

When the page loads, no access token is in memory: the frontend calls `POST /auth/refresh`, and the cookie, if still valid, restores the session. Without any refresh cookie (a visitor who never signed in, or after signing out), the answer is `204` without body: being signed out is not an error, so the browser logs nothing in red. An expired or invalid cookie still answers `401` and clears it.

Each sign-in also **deletes the user's expired refresh tokens**, so the table does not grow forever, without a scheduled job. Revoked tokens are kept until they expire: they are what detects a replay. A stolen token replayed after its expiry is therefore simply refused (`401`) without revoking its family; it was unusable anyway.

### Settings

Every duration and rule that may change per environment is read from `backend/.env` (see the backend README): `ACCESS_TOKEN_TTL_MINUTES` (15), `REFRESH_TOKEN_TTL_DAYS` (30), `PASSWORD_MIN_LENGTH` (8), `RECENT_AUTHENTICATION_MAX_AGE_MINUTES` (5), `GOOGLE_LOGIN_ATTEMPT_TTL_MINUTES` (10), `GOOGLE_HTTP_TIMEOUT_SECONDS` (10), `EMAIL_VERIFICATION_TTL_HOURS` (24), `PASSWORD_RESET_TTL_MINUTES` (30), `EMAIL_COOLDOWN_SECONDS` (60), `ACCOUNT_EXPORT_COOLDOWN_SECONDS` (60). Changing them only needs a restart of the backend. The frontend does not duplicate `PASSWORD_MIN_LENGTH`: it shows the message of the `422`.

### Endpoints

| Method and path                                                     | Auth                                                    | Success                                                                                                      | Errors                                                                                                                  |
| ------------------------------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| `POST /auth/register`                                               | — (`language` optional: language of the email)          | `201` `TokenResponse` + refresh cookie; confirmation email sent                                              | `409`, `422`                                                                                                            |
| `POST /auth/login`                                                  | —                                                       | `200` `TokenResponse` + refresh cookie                                                                       | `401`, `403` (banned account), `422`                                                                                    |
| `POST /auth/refresh`                                                | refresh cookie                                          | `200` `TokenResponse` + new refresh cookie; `204` without any refresh cookie (not signed in)                 | `401` (cookie cleared)                                                                                                  |
| `POST /auth/logout`                                                 | refresh cookie (optional)                               | `204`, family revoked, access tokens refused, cookie cleared                                                 | —                                                                                                                       |
| `GET /auth/me`                                                      | Bearer                                                  | `200` `UserResponse`                                                                                         | `401` (`WWW-Authenticate: Bearer`)                                                                                      |
| `GET /auth/me/export`                                               | Bearer                                                  | `200` `AccountExportResponse`, as an attachment (`Content-Disposition`, `Cache-Control: no-store`)           | `401`, `429` `account_export_too_soon` (`params.retry_at`)                                                              |
| `POST /auth/email/verification`                                     | Bearer + `{language}`                                   | `204`; email sent again, unless the address is confirmed or the previous email is too recent                 | `401`                                                                                                                   |
| `POST /auth/email/verify`                                           | — + `{token}`                                           | `204`, address confirmed (a second use changes nothing)                                                      | `400` `invalid_token`, `422`                                                                                            |
| `POST /auth/password/forgot`                                        | — + `{email, language}`                                 | `204` in every case; reset email sent if an account uses the address (unless the previous one is too recent) | `422`                                                                                                                   |
| `POST /auth/password/reset`                                         | — + `{token, password}`                                 | `204`, password replaced, every session closed, address confirmed                                            | `400` `invalid_token`, `422` (e.g. `password_too_short`)                                                                |
| `DELETE /auth/me`                                                   | Bearer + `{password}` body (empty for a Google account) | `204`, user, sessions and Google identity deleted, cookie cleared                                            | `401`, `403` (wrong password, or Google sign-in too old), `422`                                                         |
| `GET /auth/google/login?next=delete-account` or `?return_to=<path>` | —                                                       | `302` to Google + `google_login` cookie (`next` and `return_to` optional)                                    | `302` to `/login?error=google_unavailable`; `422` for any other `next`, or a `return_to` that is not a path of the site |
| `GET /auth/google/callback`                                         | `google_login` cookie                                   | `302` to `/` (or `/?confirm=delete-account`, or `return_to`) + refresh cookie                                | `302` to `/login?error=<code>`                                                                                          |
| `GET /auth/google/ban-notice`                                       | `google_ban_notice` cookie                              | `204`: nothing to show (no valid cookie, or the ban is over)                                                 | `403` `account_banned` or `account_banned_until` (Banned accounts)                                                      |

`TokenResponse` is `{access_token, token_type: "bearer", expires_in}` (seconds). `UserResponse` is `{id, email, display_name, has_password, email_verified, created_at}`; the password hash is never returned.

### Refresh cookie

`refresh_token=<token>; HttpOnly; Secure; SameSite=Strict; Path=/api/auth; Max-Age=2592000`

- `HttpOnly`: invisible to JavaScript.
- `Secure`: HTTPS only. Disabled locally with `AUTH_COOKIE_SECURE=false`, since the development server uses HTTP.
- `SameSite=Strict`: never sent by a request coming from another site, which protects the cookie routes against CSRF.
- `Path=/api/auth`: sent only to the authentication routes, not to the rest of the API. The API is served under `/api` (`AUTH_COOKIE_PATH`).

Frontend and backend are served from the same origin (FastAPI serves the frontend in production, the Vite proxy forwards `/api` in development), so no CORS configuration is needed.

### Email confirmation

- **Link**: `{FRONTEND_BASE_URL}/verify-email?token=<JWT>`, sent by email ([emails guide](emails.md)). The JWT (type `email_verification`, signed with `JWT_SECRET_KEY`) holds the user id and a **fingerprint** of the address (truncated SHA-256), never the address itself: a JWT can be read without the key, and a URL can end up in logs. It is not stored: if the account's address changes, the fingerprint no longer matches and the link is refused.
- **Confirmation on click**: the page waits for a click on "Confirmer mon adresse" before calling the API, so that a tool that opens the links of emails to analyse them (antispam) does not confirm the address in place of the user.
- **Sending again**: `POST /auth/email/verification` sends nothing if the address is already confirmed, or if the previous email is less than `EMAIL_COOLDOWN_SECONDS` old (`users.verification_email_sent_at`): this prevents flooding a mailbox. The answer is `204` in every case.
- **Existing accounts** (migration `fe4d7859b473`): those linked to Google are confirmed, the others are not and can ask for the email again.

### Password reset

- **Same answer for everyone**: `POST /auth/password/forgot` answers `204` whether an account uses the address or not, and the email is sent in the background, so neither the answer nor its duration reveals who is registered. The page shows a neutral message ("Si un compte existe pour cette adresse…").
- **Link**: `{FRONTEND_BASE_URL}/reset-password?token=<JWT>`. The JWT (type `password_reset`) holds the user id and a **fingerprint of the current password** (HMAC-SHA256 of the hash with `JWT_SECRET_KEY`, truncated). As soon as the password changes, the fingerprint no longer matches: the link **works only once**, and every older link becomes useless, without storing anything. It is valid `PASSWORD_RESET_TTL_MINUTES` (30 min).
- **After the reset**: the new password follows the usual rules (`PASSWORD_MIN_LENGTH`); **every session of the account is closed** and its access tokens are refused (the old password may have been stolen), including the one of the browser in use, which forgets its session; the address becomes confirmed, since opening the link proves its ownership.
- **Account without password** (created with Google): the same flow sets a password; the account keeps its Google sign-in.
- **Frequency**: at most one reset email every `EMAIL_COOLDOWN_SECONDS` per account (`users.password_reset_email_sent_at`); a request that comes too soon is ignored, with the same answer.

### Account deletion

Deletion is **permanent** (no soft delete): the `users` row is deleted, and the database removes its refresh tokens through `ON DELETE CASCADE`, so every session of the account ends at once. The access tokens already issued are refused too, since `get_current_user` no longer finds the user. Before the deletion, the rooms the user is room admin of are closed like a manual close: a game in progress is closed first and the sockets are closed ([rooms guide](rooms.md#26-closing-a-room)).

The current password is required: a stolen access token alone is not enough to delete an account. A wrong password returns `403`, not `401`: the user is authenticated, and a `401` would make the frontend try to refresh the session for nothing.

An account created with Google has no password to ask for. Its confirmation is a **recent sign-in**: the `auth_time` claim of the access token (time of the original sign-in, kept across refreshes) must be more recent than `RECENT_AUTHENTICATION_MAX_AGE_MINUTES` (5 minutes by default). Otherwise the API answers `403`; the dialog then offers "Se reconnecter avec Google" (`/api/auth/google/login?next=delete-account`), and once back, the settings panel opens with the deletion dialog (`/?confirm=delete-account`). The Google identity is deleted with the account (`ON DELETE CASCADE`).

### Account data export

`GET /auth/me/export` answers a copy of the personal data of the account (GDPR right of access and portability), as a JSON attachment named `tierlist-data.json`; the frontend saves it as `tierlist-donnees-YYYY-MM-DD.json` (`tierlist-data-…` in English). It contains:

- `account`: email, display name, role, whether a password is set, email confirmation date, emails of the linked Google identities, creation date;
- `templates`: every owned template, **deleted ones included** until their purge, with tags, tiers and tiles; the image URL of a tile is `null` when moderation removed the image;
- `rooms`: the rooms where the account has a seat (code, link, status, host or not, template name, join date);
- `games`: the closed games the account played or hosted, with **only its own placements**: the final ones (`placements`) and, in round order, the round ones (`round_placements`: tier or `null` when absent, decision time, re-drops); the results link is `null` when moderation hid the game.
- `images`: every image uploaded by the account, with its moderation status and reason; the URL is `null` when moderation hid or deleted it;
- `likes` and `favorites`: the templates of other accounts it liked or kept, with their id and name;
- `reports`: the reports it sent (content type and id, reason, details, status, dates), without the label of the reported content;
- `bans`: its bans (reason, dates), without the super admin who decided them.

The JSON is indented (`IndentedJSONResponse`, `core/json_file.py`) so the file is readable as it is. It never contains the password hash, a token, `token_version`, nor the email or name of another account. It covers every kind of personal data listed by the privacy policy. The interface language is not exported: the server does not store it.

Two exports of the same account are spaced by `ACCOUNT_EXPORT_COOLDOWN_SECONDS` (60 by default): `users.data_exported_at` keeps the time of the last one, read under a row lock (`SELECT … FOR UPDATE`) so that two simultaneous requests cannot both pass. Too soon, the API answers `429` `account_export_too_soon` with `params.retry_at`. The data is loaded by a fixed number of queries, whatever the number of templates and games (`AccountExportService`, `api/presenters/account_export.py`).

When a feature adds personal data, the export must cover it (AGENTS.md §51).

### Super admins

The application founders moderate everything ([permissions](../product/permissions.md#moderation), US-1.1). An account has a **role**, `users.role`: `user` (the default) or `super_admin` (`UserRole`, `models/enums.py`).

- **Never granted by the app**: no request schema contains `role` (a contract test checks it), and `GET /auth/me` only reads it. It is granted outside the app: `scripts/set_super_admin.py` in local development ([backend README](../../backend/README.md#super-admin-role-local)), a SQL command in staging and production ([deployment guide](deployment.md#512-super-admins)).
- **Checked on every moderation route** by `get_current_super_admin` (`SuperAdminDep`): another account gets `403` `super_admin_required`. `403` and not `401`, for the same reason as the account deletion: the user is authenticated.
- **Read again at each request**: the dependency loads the user from the database, so granting or revoking applies to the next request, without signing in again. The interface (moderation link, `/moderation`) shows it after a page reload, since the current user is cached for the session.
- The moderation area of the frontend is hidden from other accounts (`RequireSuperAdmin` shows the not found page), for comfort only.
- Every moderation decision is written to the moderation log ([moderation guide](moderation.md)).

### Banned accounts

A super admin can ban an account, temporarily or permanently, with a reason (US-1.8; the `account_bans` table and the moderation rules are in the [moderation guide](moderation.md#29-account-bans)). A ban acts on authentication in two ways.

- **Signed out everywhere** at once, like after a password reset: the ban revokes every refresh token of the account (no session can be refreshed any more) and increments `users.token_version`, so every access token already issued is refused at its next request (§2 "Two tokens"). The frontend then finds no session to refresh and goes back to the signed-out state.
- **Sign-in refused** while the ban is active (`AuthService._check_not_banned`, which reads the active ban with `get_active_ban`):
  - **with a password**, the ban is checked **after** the password: a wrong password still gets `401` `invalid_credentials`, so the answer tells nothing about an account to whoever does not know its password. With the right password, the answer is `403` `account_banned` (permanent ban, `params.reason`) or `account_banned_until` (temporary ban, `params.reason` and `params.ends_at`, an ISO date); the login page shows the reason and the end (`translateError` turns the `*_at` params into dates for the i18next `datetime` formatter);
  - **with Google**, the ban is checked once the account is found, linked or created; the callback redirects to `/login?error=google_account_banned`. The reason and the date have no place in a URL (they would end up in logs and in the history), and an account created with Google has no password to read them with. So the callback also sets the **`google_ban_notice` cookie**: a JWT signed with `JWT_SECRET_KEY` that only names the account, `HttpOnly`, limited to `/api/auth/google`, for `GOOGLE_LOGIN_ATTEMPT_TTL_MINUTES`. The login page then calls `GET /auth/google/ban-notice` (`useGoogleBanNotice`), which reads the active ban again and answers the same `403` as a password sign-in. If there is nothing to show (`204`: ban lifted or over, cookie expired) or the call fails, the page shows a general message.
- **Refreshing** is refused too (`401` `session_expired`, and the token family is revoked). A ban revokes the sessions, but not the token of a sign-in or a refresh still in progress, which it cannot see: without this check, that token would keep the banned account signed in, rotation after rotation.
- **Realtime sockets** of the account are closed with `4401` `not_authenticated` once the ban is committed, and its seats are set disconnected, so an "everyone placed" round does not wait for it (`GameService.disconnect_banned_account`, passed as `after_ban`); the client tries one refresh, which is refused, and stops.
- A temporary ban ends by itself (the end is compared with the current time at each sign-in); a lifted ban lets the account sign in again. Neither opens a session: the person signs in again.
- A super admin can never be banned.

The moderation routes add their own codes, translated under `errors.api.*` like the others: `account_not_found` (`404`), `cannot_ban_super_admin` (`409`), `account_not_banned` (`409`), `ban_end_in_past` (`422`) ([moderation guide](moderation.md#29-account-bans)).

### Google sign-in (OpenID Connect)

TierList is an **OpenID Connect client** of Google: it does not issue tokens to other applications. Google only proves who the user is; the session is then the same as after a password sign-in (access token + refresh cookie).

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as API (/auth/google)
    participant G as Google
    B->>A: GET /auth/google/login
    A-->>B: 302 to Google + google_login cookie (state, nonce, PKCE verifier, signed)
    B->>G: sign in, choose the account
    G-->>B: 302 to /api/auth/google/callback?code&state
    B->>A: GET /auth/google/callback + google_login cookie
    A->>A: state from Google = state from the cookie?
    A->>G: POST token endpoint (code, client secret, PKCE verifier)
    G-->>A: id_token (JWT signed by Google)
    A->>A: check signature (Google keys), iss, aud, exp, nonce
    A->>A: find, link or create the account
    A-->>B: 302 to / + refresh cookie, google_login cookie cleared
    B->>A: POST /auth/refresh (page load), as after any sign-in
```

- **`state`** must come back unchanged: it ties Google's answer to this browser (CSRF protection).
- **`nonce`** is copied by Google into the `id_token`: a token issued for another sign-in is refused.
- **PKCE** (`code_challenge` S256): an intercepted authorization code is useless without the verifier kept in the cookie.
- The **`google_login` cookie** holds these three values for `GOOGLE_LOGIN_ATTEMPT_TTL_MINUTES` (10 minutes by default), signed as a JWT with `JWT_SECRET_KEY` (the browser cannot change it). It is `HttpOnly`, limited to `/api/auth/google`, and `SameSite=Lax`, not `Strict`: the return from Google is a navigation coming from another site, for which the browser would not send a `Strict` cookie. It is cleared as soon as it has been used.
- **Where the browser comes back**: the home page by default. `next=delete-account` comes back to the deletion dialog (§Account deletion); `return_to=<path>` comes back to the page the user asked for before signing in (a room, a public template page, a protected page: US-2.4, #273), and `next` wins when both are given. Both are kept in the signed `google_login` cookie, so they cannot be changed after `/auth/google/login`. `return_to` must be a path of the site (`GOOGLE_RETURN_TO_PATTERN`, `app/constants/auth.py`): it starts with a single `/`, never `//` or `/\` (which a browser would read as another site), has no scheme, space or control character, and at most `GOOGLE_RETURN_TO_MAX_LENGTH` (2,000) characters; otherwise `422`. So there is no open redirect.
- The **`id_token`** is checked against Google's public keys (JWKS, cached), with algorithm RS256, issuer `accounts.google.com`, audience `GOOGLE_CLIENT_ID`, expiry and nonce. `iat` and `exp` allow 60 seconds of clock skew with Google (`GOOGLE_ID_TOKEN_CLOCK_SKEW_SECONDS`): without it, a token issued by a Google clock slightly ahead of ours would be refused as "not yet valid".

**Finding the account**, in this order:

1. the Google identity (claim `sub`, stable even if the email changes) is already linked: sign-in to that account;
2. otherwise, an account already uses this email: the Google identity is linked to it. If that account's address was **never confirmed**, its password is also **removed**, its sessions are closed and the address becomes confirmed (see below);
3. otherwise: a new account **without password** is created.

Cases 2 and 3 require `email_verified` from Google: otherwise anyone could take over an existing account, or reserve someone else's address.

Two **simultaneous first sign-ins** (double click, two tabs) can both reach case 2 or 3. The uniqueness constraints (`users.email`, `oauth_accounts` `(provider, provider_subject)`) let only one of them write; the other one is rolled back and tried again once, and then finds the account in case 1 or 2.

**Why the password of an unconfirmed account is removed**: without it, someone could register with the Gmail address of another person, before her, and choose the password. When the real owner later signs in with Google, her Google identity would be linked to that account, whose password the other person knows: both would share the account (_pre-account takeover_). Google proves who owns the address, so the password set by someone else, and the sessions opened with it, are dropped. A real owner who had registered with a password can still sign in with Google. Identities are stored in the `oauth_accounts` table (`provider`, `provider_subject`, unique together).

**Setting up Google** (Google Cloud Console → APIs & Services → Credentials):

1. Configure the OAuth consent screen (application name, support email; scopes `openid`, `email`, `profile`).
2. Create an **OAuth client ID** of type **Web application**.
3. Add the **authorized redirect URI** exactly as `GOOGLE_REDIRECT_URI`: `http://localhost:5173/api/auth/google/callback` in development, `https://<domain>/api/auth/google/callback` in production.
4. Copy the client ID and secret into `backend/.env` (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`), then restart the backend.

Without these two variables, the "Continuer avec Google" link leads back to `/login` with "La connexion avec Google n'est pas disponible pour le moment."

### Security choices

- **Passwords** are hashed with **Argon2id** (`pwdlib`, recommended parameters). The plain password is never stored or logged.
- **Same answer for unknown email and wrong password**: same message, and when the email is unknown a dummy hash is still verified, so that the response time does not reveal which emails have an account.
- **JWT algorithm pinned** to HS256 on decoding: a token signed with another algorithm, or unsigned (`alg: none`), is rejected.
- **Logs** contain the user id, never the password, the tokens or the email. A replayed refresh token is logged as a warning.
- Registration does reveal that an email is taken (`409`): the usual trade-off of a registration form.
- **Repeated attempts** on sign-in, registration and the email links are limited by Cloudflare, per IP, before the app ([deployment guide §5.3](deployment.md#53-domain-and-cloudflare)).

### Known limitations

- **A realtime channel opened at the very moment of a ban** (its token checked just before the ban is committed, its socket registered just after the sockets are closed) stays open until its next disconnection. It only receives the events of rooms where the account already has a seat.
- **A banned account created with Google** has no password to read the reason of its ban at sign-in: it can set one with "Mot de passe oublié ?", or write to us.
- **Several tabs restoring the session at the same moment** (e.g. reopening the browser with many tabs) can present the same refresh token twice. The second one is treated as a theft and the session is closed: the user signs in again. Within one tab, refreshes are shared so this cannot happen.

## 3. In the code

### Backend (`backend/app/`)

| Layer         | File                                                                                                                                                                                                                                                                                                                         | Content                                                                                                                                                                                                                                                                                                        |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Routes        | `api/routes/auth.py`                                                                                                                                                                                                                                                                                                         | The fourteen `/auth` routes, including `/auth/google/login`, `/auth/google/callback` and `/auth/google/ban-notice`; set and clear the cookies; map domain errors to `AppHTTPException` (with an `ErrorCode`) or to redirections.                                                                               |
| Dependencies  | `api/dependencies.py`                                                                                                                                                                                                                                                                                                        | `get_auth_service`, `get_current_session` (Bearer token → user + `auth_time`, otherwise 401), `get_current_user` (the user only), `get_current_super_admin` (`SuperAdminDep`: a super admin, otherwise 403) `get_google_oauth_client` (`None` when Google is not configured) and `get_account_export_service`. |
| Schemas       | `schemas/auth.py`, `schemas/account_export.py`                                                                                                                                                                                                                                                                               | `RegisterRequest`, `LoginRequest`, `TokenResponse`, `UserResponse`, `EmailVerificationRequest`, `VerifyEmailRequest`, `ForgotPasswordRequest`, `ResetPasswordRequest` (the last two share the `NewPassword` rule with registration); `AccountExportResponse` and its `Exported*` parts.                        |
| Service       | `services/auth.py`, `services/account_export.py`                                                                                                                                                                                                                                                                             | `AuthService`: register, login, Google sign-in (find, link or create), refusal of a banned account (`_check_not_banned`), refresh with rotation and theft detection, logout, account deletion. Owns the transactions (`commit`). `AccountExportService`: account data export, spaced by the cooldown.          |
| Google client | `services/google_oauth.py`                                                                                                                                                                                                                                                                                                   | `GoogleLoginAttempt` (state, nonce, PKCE, signed cookie) and `GoogleOAuthClient` (authorization URL, code exchange with `httpx`, `id_token` check with the JWKS).                                                                                                                                              |
| Repositories  | `repositories/users.py`, `repositories/refresh_tokens.py`, `repositories/oauth_accounts.py`, `repositories/account_bans.py`                                                                                                                                                                                                  | Queries only. The refresh token is read `FOR UPDATE` so two simultaneous refreshes are processed one after the other.                                                                                                                                                                                          |
| Models        | `models/user.py`, `models/refresh_token.py`, `models/oauth_account.py`                                                                                                                                                                                                                                                       | `User` (`users` table, `password_hash` empty for a Google account, `role` `user` or `super_admin`), `RefreshToken` (`refresh_tokens`) and `OAuthAccount` (`oauth_accounts`), both `ON DELETE CASCADE` towards `users`.                                                                                         |
| Crypto        | `core/security.py`                                                                                                                                                                                                                                                                                                           | Pure functions: Argon2id hashing, JWT creation and decoding, refresh token generation and hashing.                                                                                                                                                                                                             |
| Exceptions    | `exceptions/auth.py`, `exceptions/google.py`, `exceptions/http.py`                                                                                                                                                                                                                                                           | Every domain exception (`InvalidCredentialsError`, `InvalidRefreshTokenError`, `AccountBannedError` with the reason and the end, `GoogleAuthError`…), raised by services and mapped by routes; `AppHTTPException`, the HTTP error carrying the error code.                                                     |
| Constants     | `constants/auth.py`, `constants/google.py`, `constants/error_codes.py`, `constants/messages.py`                                                                                                                                                                                                                              | Cookie names, token types, lengths, frontend paths, Google URLs, API error codes (`ErrorCode`), developer-facing API messages (English).                                                                                                                                                                       |
| Configuration | `core/config.py`                                                                                                                                                                                                                                                                                                             | `JWT_SECRET_KEY`, `ACCESS_TOKEN_TTL_MINUTES`, `REFRESH_TOKEN_TTL_DAYS`, `AUTH_COOKIE_SECURE`, `AUTH_COOKIE_PATH`, `ACCOUNT_EXPORT_COOLDOWN_SECONDS`.                                                                                                                                                           |
| Migrations    | `migrations/versions/93f9cc04b237_create_users_and_refresh_tokens.py`, `95119a855a83_add_oauth_accounts_and_optional_.py`, `fe4d7859b473_add_email_verification_to_users.py`, `21df5503e778_add_password_reset_email_time_to_users.py`, `621c76d01e4b_add_role_to_users.py`, `b8d3e5f1c2a4_add_data_export_time_to_users.py` | Create the tables; the second one adds `oauth_accounts` and makes the password optional; the third one adds `email_verified_at` and `verification_email_sent_at`; the fourth one adds `password_reset_email_sent_at`; the fifth one adds `role`; the sixth one adds `data_exported_at`.                        |

**Protecting a new endpoint**: add the `get_current_user` dependency. The route then receives the authenticated user, and the OpenAPI schema shows the Bearer requirement.

```python
from typing import Annotated

from fastapi import Depends

from app.api.dependencies import get_current_user
from app.models.user import User


@router.get("/tierlists")
def list_tierlists(
    user: Annotated[User, Depends(get_current_user)],
) -> list[TierListResponse]: ...
```

**Protecting a moderation endpoint**: use `SuperAdminDep` (§2 "Super admins") and declare `SUPER_ADMIN_RESPONSES` (`api/responses.py`: `401` and `403`) in the OpenAPI schema.

```python
from app.api.dependencies import SuperAdminDep
from app.api.responses import SUPER_ADMIN_RESPONSES


@router.get("/moderation/reports", responses=SUPER_ADMIN_RESPONSES)
def list_reports(super_admin: SuperAdminDep) -> list[ReportResponse]: ...
```

### Frontend (`frontend/src/`)

| File                                                          | Content                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `api/client.ts`                                               | In-memory access token (`setAccessToken`), middleware that adds `Authorization` and, on a `401`, refreshes **once** (shared between concurrent requests) then retries; a network failure of that retry becomes a `NetworkError`, like any other request. When the refresh answers `401` while a token was in memory, the session has ended: `onSessionEnded` tells its listeners (none on page load, where a `401` only means "not signed in"). A refresh that finds no session leaves alone a token set meanwhile (a sign-in during the refresh) and does not count as done, so the request of the previous session is not sent again with the new token; a refresh that fails on the server side keeps the token. |
| `errors/apiError.ts`, `errors/googleError.ts`                 | `ApiError` (with the API `code` and `params`), `getFieldErrors` (422 errors per field) and the functions that translate an error code into a message.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| `constants/`                                                  | `auth.ts` (limits, Google path, session routes, query key), `routes.ts`, `http.ts`, `i18n.ts` (languages).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| `i18n/locales/`                                               | Every text of the pages and every error message, in French (`fr.ts`) and English (`en.ts`): `auth.*`, `account.*`, `errors.api.*`, `errors.field.*`, `errors.google.*`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `api/auth.ts`                                                 | `register`, `login`, `logout`, `getMe`, `getCurrentUser` (restores the session at load) and the hooks `useCurrentUser`, `useRegister`, `useLogin`, `useLogout`. `useForgetEndedSession` (mounted once by `Layout`) clears the cache when the session ends. Clearing keeps the current user query and sets it to `null`, so that the components still on screen (header, `RequireAuth`) see the change.                                                                                                                                                                                                                                                                                                              |
| `auth/RequireAuth.tsx`                                        | Route guard: loading, error, redirect to `/login` (remembering the requested page), or the private page.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `auth/RequireSuperAdmin.tsx`, `auth/superAdmin.ts`            | Guard of `/moderation`, inside `RequireAuth`: an account that is not a super admin sees the not found page; `isSuperAdmin(user)` also shows or hides the `Modération` link of `MainNav`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| `auth/RedirectIfSignedIn.tsx`, `auth/signInRedirect.ts`       | Guard of `/login` and `/register`: a signed-in user is sent where they were going. `signInRedirectState` / `pathAfterSignIn` remember the requested page, query string included; the login and sign-up pages both go back to it, and their links to each other keep it.                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| `pages/LoginPage.tsx`, `pages/RegisterPage.tsx`               | Forms with labelled fields, field errors, backend message, button disabled while sending, "Continuer avec Google" link (`components/GoogleSignInLink.tsx`, with `?return_to=` the requested page, unless it is the home page); the login page explains the `?error=` codes of the Google return.                                                                                                                                                                                                                                                                                                                                                                                                                    |
| `components/TextField.tsx`                                    | Labelled input whose error is linked with `aria-describedby`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `components/DeleteAccountDialog.tsx`                          | "Supprimer mon compte" button and native `<dialog>` (opened with `showModal()`: the browser traps the focus and closes it with Escape). It asks for the password, or for a Google account offers to sign in again when the API answers `403`. Shown in the settings panel (`components/SettingsPanel.tsx`), which opens itself, then this dialog, when the page has `?confirm=delete-account`. On success, the session and the query cache are cleared and the user goes to `/login`.                                                                                                                                                                                                                               |
| `components/ExportAccountDataButton.tsx`                      | "Télécharger mes données" button of the settings panel: calls `useExportAccountData` (`api/auth.ts`), reads the answer as a Blob and saves it as is with `browser/downloadFile.ts` (`<a download>`); shows the translated `429` with the retry time.                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `pages/VerifyEmailPage.tsx`                                   | Page of the link received by email: reads `token`, confirms the address on click (`useVerifyEmail`), explains an invalid or incomplete link.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `components/EmailVerificationBanner.tsx`                      | Home page banner while the address is not confirmed, with "Renvoyer l'email" (`useRequestEmailVerification`). It reads the current user itself with `useCurrentUser({ refreshUntilEmailVerified: true })`: while the email is unconfirmed, the account is read again on mount and when the tab comes back, once its cached copy is more than 10 s old (`UNVERIFIED_ACCOUNT_STALE_MS`, a short `staleTime`), so the banner goes away once the email is confirmed in another tab or device. The editor uses the same refresh for its notice ([templates guide](templates.md#28-visibility)); `ResendVerificationEmailButton` is shared by both.                                                                       |
| `pages/ForgotPasswordPage.tsx`, `pages/ResetPasswordPage.tsx` | Forgotten password: email form then neutral message; new password form from the link received (`useForgotPassword`, `useResetPassword`, which forgets the session of this browser).                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `App.tsx`                                                     | Routes (`react-router`): `/login`, `/register`, public `/` (visitor or signed-in home), unknown paths redirected to `/`.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |

The current user is **server state**, kept in the TanStack Query cache under `['auth', 'me']`: no separate React context. Sign-in and registration refresh this entry; sign-out clears the whole cache.

Hiding pages in the frontend is only for comfort: the real protection is the backend checking the access token on every protected route.

### Tests

Tests: `tests/test_security.py`, `tests/test_google_oauth.py`, `tests/integration/test_auth.py`, `tests/integration/test_google_auth.py`, `tests/integration/test_account_bans.py`, `tests/integration/test_account_export.py` (backend), `src/api/client.test.ts`, `src/api/auth.test.ts`, `src/errors/apiError.test.ts`, `src/App.test.tsx`, `src/pages/*.test.tsx`, `src/components/DeleteAccountDialog.test.tsx`, `src/components/SettingsPanel.test.tsx` and `src/browser/downloadFile.test.ts` (frontend).
