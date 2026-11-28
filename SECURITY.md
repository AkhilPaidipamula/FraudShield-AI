# Local authentication and data handling

Public signup creates an analyst. Administrators are created by the trusted local terminal command in the README. Users choose their own passwords. The backend stores Argon2id hashes and rejects passwords shorter than 12 characters or lacking a letter or digit. Login rate limiting counts denied attempts per client-address and normalized-email pair over ten minutes.

Access tokens use HS256 JWTs with a 15-minute expiry. Each protected API request also checks that the user is active and the backing session is valid. A random refresh secret expires after seven days. Only its SHA-256 hash is stored. A conditional database update rotates that hash on refresh. Password changes, administrator recovery, role changes and deactivation revoke the affected sessions. Concurrent tabs can need a new sign-in if refresh attempts race.

Both cookies are HTTP-only and SameSite Strict. Loopback HTTP uses development-only non-Secure cookies. State-changing requests require X-FS-Request set to 1. When the browser sends an Origin header the API enforces the local allowlist. Next.js proxies the API on the same origin. Use the loopback bindings in the launch instructions. Set FRAUDSHIELD_SECRET to a private random value of at least 32 characters, or let first startup generate a local signing key. Keep local/, .env and database backups private.

| Action | Viewer | Analyst | Administrator |
|---|---|---|---|
| Read model metrics, own history and reports | Yes | Yes | Yes |
| Change own password, profile or sessions | Yes | Yes | Yes |
| Score single transactions and batches | No | Yes | Yes |
| Run labeled laboratory evaluations | No | Yes | Yes |
| Change other users’ roles or active status | No | No | Yes |
| Read audit events and system health | No | No | Yes |

Record retrieval, explanations, batch results and CSV exports apply an owner predicate in SQL. Queries use SQLAlchemy-bound parameters. File uploads require numeric features, finite ranges and valid transaction IDs. The application limits data to 20,000 rows and 16 MiB per file. Uploaded CSV text is processed as data. Numeric inputs exclude credit card numbers, CVVs, emails and merchant details.

Prediction records retain input values for reproducibility. The database is a local file without application-level encryption. Use OS access controls. Audit entries record action, resource and outcome. The signing key, private credentials, cookies and working database are excluded from the ZIP. Load joblib artifacts only from this trusted project or your own training runs. Restoring a different model requires restarting the API. Existing records retain their original version.
