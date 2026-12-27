# Security

Rules: SEC-01 to SEC-07, DEV-01 · Last updated: 2026-12-24

"to_confirm" means the repository cannot show it and Jana checks it on the server.

## 1. Encryption (SEC-02)

| Path or store | Encrypted? | Evidence |
|---|---|---|
| Browser to the server's nginx (HTTPS) | to_confirm: TLS version and certificate | Set on the server, not in this repository |
| Server nginx to the frontend container (127.0.0.1:3012) | No, plain HTTP on the same machine | `docker-compose.yml` |
| Frontend container to the backend container | No, plain HTTP inside the Docker network | `frontend/nginx.conf` (`proxy_pass http://boostseo-backend:8000/`) |
| Database `comments.db` | No, plain SQLite file | `backend/app/services/database.py` |
| Disk holding the Docker volume | to_confirm | Hostinger VPS settings |
| Backups | to_confirm | Same server (SEC-07) |
| Outbound audit requests | Only when the audited site uses HTTPS; HTTP sites are allowed | `backend/app/core/url_guard.py` |
| Secrets | None in the code; `.env` files are ignored by git | `.gitignore` |

## 2. Controls in place and missing (SEC-01)

No NCA control mapping or ISO 27001 certification exists yet. Present controls:

| In place | Where |
|---|---|
| SSRF protection with DNS pinning on every redirect | `backend/app/core/url_guard.py` |
| Rate limiting per IP address | `backend/app/core/rate_limit.py`, `backend/app/api/comments.py` |
| Input limits, honeypot, refusal of contact details | `backend/app/api/comments.py`, `backend/app/core/contact_filter.py` |
| No personal data in backend logs | `backend/app/core/log_redaction.py` (SEC-06) |
| Container runs as uid 10001, not root | `backend/Dockerfile` (SEC-03), checked in CI |
| Deleted rows overwritten (`secure_delete`) | `backend/app/services/database.py` |
| CORS closed by default | `backend/app/core/constants.py` |
| Tests run in a container with no network; production image has no tests | `Jenkinsfile` |
| Security headers (HSTS and related) | Server nginx, outside this repository: to_confirm |

| Missing or not confirmed | Rule |
|---|---|
| Mapping to NCA controls or ISO 27001 | SEC-01 |
| Encryption at rest for the database and backups | SEC-02 |
| Server access list, and removal of leavers' access | SEC-03: to_confirm |
| Redaction in the nginx logs: they hold the full IP address and the audited URL for 14 days on the server and about 3 to 4 days in the frontend container (Jana, 2026-12-23) | SEC-06 |
| Tamper-proof audit log of access to and changes of personal data | SEC-04 |
| Backups off the server, encrypted, with a tested restore | SEC-07 |
| Dependency and secret scanning in CI | DEV-02 |

## 3. Non-root container (SEC-03)

The backend runs as uid and gid 10001. A new, empty volume takes that owner from the image. The existing production volume was created by root, so its owner must be changed **once, before the first deploy** of this version. Without it the container exits with "attempt to write a readonly database" and the data stays untouched (tested locally).

### Before the deploy (run on the server)

```bash
# 1. The image the backend runs now (the old version, which runs as root)
IMG=$(docker inspect -f '{{.Image}}' boostseo-backend); echo "$IMG"

# 2. Stop the backend so nothing writes during the copy
docker stop boostseo-backend

# 3. Safety copy of the database, inside the same volume
docker run --rm --user 0:0 --entrypoint cp -v boostseo_boostseo-comments-data:/app/data "$IMG" -p /app/data/comments.db /app/data/comments.db.before-uid-10001

# 4. Give the volume to uid 10001
docker run --rm --user 0:0 --entrypoint chown -v boostseo_boostseo-comments-data:/app/data "$IMG" -R 10001:10001 /app/data

# 5. Check: every file should show 10001 10001
docker run --rm --user 0:0 --entrypoint ls -v boostseo_boostseo-comments-data:/app/data "$IMG" -ln /app/data

# 6. Start the old version again until the deploy (root can still write)
docker start boostseo-backend
```

Then deploy through the `production` branch as usual.

### After the deploy

```bash
docker exec boostseo-backend id -u                       # expect 10001
docker exec boostseo-backend python -m app.cli list      # expect "No open requests."
docker exec boostseo-backend python -c "import sqlite3; c = sqlite3.connect('/app/data/comments.db'); print(c.execute('SELECT COUNT(*) FROM comments').fetchone(), c.execute('SELECT data_category, records FROM deletion_log').fetchall())"
```

The comment count must match the count before the deploy, and `deletion_log` must show `comment_email` with the number of stored emails.

When the site has worked for a day, delete the safety copy. **It still holds the emails:**

```bash
docker exec boostseo-backend rm /app/data/comments.db.before-uid-10001
```

### Rolling back

- **The new container does not start** (for example, step 4 was skipped): Jenkins puts back the previous images by itself. The database is unchanged, because the upgrade stops before writing.
- **The old code must come back after the upgrade ran:** the old code can show comments but cannot save new ones (it still expects the email column). Restore the copy and give the volume back to root. Comments posted since the deploy are lost, and the restored copy brings back the emails, so they must be removed again later.

```bash
docker stop boostseo-backend
docker run --rm --user 0:0 --entrypoint sh -v boostseo_boostseo-comments-data:/app/data "$IMG" -c 'cp -p /app/data/comments.db.before-uid-10001 /app/data/comments.db && rm -f /app/data/comments.db-journal && chown -R 0:0 /app/data'
# then, from the Jenkins workspace of the production branch:
docker tag boostseo-boostseo-backend:rollback boostseo-boostseo-backend:latest
docker compose up -d --no-build --force-recreate boostseo-backend
```

`$IMG` must still hold the old image id from step 1. If the shell was closed, use `boostseo-boostseo-backend:rollback` instead.

Use `docker exec` without `-u 0` for every later command, so no file in the volume becomes owned by root again.

## 4. Backups (SEC-07)

Backups are kept on the same server as the data, so one incident can destroy both. The comments are copied once a day and each copy is kept for 7 days (Jana, 2026-12-23). Encryption and a restore test are to_confirm.

Backups made before the release without emails is deployed still contain commenters' emails. **Decision (Jana, 2026-12-23):** they are left to expire on their own. The last of them expires 7 days after that release is deployed to production (`old_backups` in [data-map.yaml](data-map.yaml)). The safety copy from section 3 does not expire: it must be deleted by hand. If such a backup is ever restored, the app removes the emails again and hides the old comments when it starts, but comments deleted since that backup come back and must be deleted again.

## 5. Known limitations

- **SEC-05:** CI builds and tests run on the same Docker host as production, and there is no separate staging environment. Tests use temporary databases, never the production volume.
- **DEV-01:** AI-assisted code is not marked consistently in commits or pull requests, so a reviewer cannot always tell which changes were AI-generated. All changes still go through review and CI before merging.
