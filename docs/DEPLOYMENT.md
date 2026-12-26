# Deployment guide

How to run Syntech Academy in production. Nothing described here has been set up yet: there is no host, domain, certificate, email provider or monitoring. See the [platform guide](PLATFORM.md) for how the product works and the [audit](TECHNICAL_SECURITY_AUDIT.md) for what blocks a launch.

## What production needs

| Part | Requirement |
|---|---|
| Web server | An HTTPS proxy in front of Waitress on the same machine or a private network |
| Database | PostgreSQL 17, with separate accounts for the site, migrations and backups |
| Scheduler | One job that runs `portal maintenance` every five minutes |
| Email | An SMTP account that accepts implicit TLS, usually on port 465 |
| Storage | Encrypted backups away from the database, and a small file for the erasure list on another disk |
| Watching | An outside check of `/health`, log collection and a person who responds |

There is no Redis, Celery or other queue service. Accounts, sessions, login limits and waiting email are all stored in PostgreSQL, so several Waitress processes can run behind one proxy if they share the same `FLASK_SECRET_KEY`.

## Settings and secrets

[.env.example](../.env.example) lists every setting. The site reads process environment variables, not that file. Keep `FLASK_SECRET_KEY`, `DATABASE_URL` and `SMTP_PASSWORD` in the host's secret store and out of command history.

[wsgi.py](../wsgi.py) refuses to start unless these are present and valid: a `FLASK_SECRET_KEY` of at least 32 characters, a `postgresql+psycopg://` address, an HTTPS `PUBLIC_URL` with no path, and `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` and `MAIL_FROM`. If the database is on another machine, add `?sslmode=verify-full` to its address. Set `APP_ENV=production` and `ALLOW_DEMO=0`.

Changing `FLASK_SECRET_KEY` logs everyone out and stops every private link that has not been used. Messages waiting in the queue are then marked failed, and people need to ask again. Do it after a suspected leak.

## Database accounts

Use three accounts, so that a fault in the site cannot change the structure of the database. Run this once as a database administrator, and set passwords with `\password`.

```sql
CREATE ROLE academy_owner LOGIN;
CREATE ROLE academy_app LOGIN;
CREATE ROLE academy_backup LOGIN;
CREATE DATABASE academy OWNER academy_owner;
\connect academy
REVOKE ALL ON DATABASE academy FROM PUBLIC;
GRANT CONNECT ON DATABASE academy TO academy_app, academy_backup;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO academy_owner;
GRANT USAGE ON SCHEMA public TO academy_app;
ALTER DEFAULT PRIVILEGES FOR ROLE academy_owner IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO academy_app;
ALTER DEFAULT PRIVILEGES FOR ROLE academy_owner IN SCHEMA public
  GRANT USAGE ON SEQUENCES TO academy_app;
GRANT pg_read_all_data TO academy_backup;
```

These grants were tried on a disposable PostgreSQL 17 server. The site account could run the site, send mail, erase an account and run maintenance. It could not create, drop or truncate a table.

If tables already exist under another owner, transfer them to `academy_owner` and grant the same rights on the existing tables and sequences.

## Release steps

1. Wait for the [automated checks](#automated-checks) to pass.
2. Take a backup.
3. Run the migration with the owner account. The site itself never needs that account.
4. Restart the site and the mail worker, if you use one.
5. Check `/health`, log in, and open **Service health** on the platform overview.

```powershell
$python = '.\.venv\Scripts\python.exe'
# In a session where DATABASE_URL holds the academy_owner address:
& $python -m flask --app wsgi db upgrade
# In a session where DATABASE_URL holds the academy_app address, on first setup only:
& $python -m flask --app wsgi portal provision academyadmin admin@example.org
& $python -m waitress --listen=127.0.0.1:8080 --url-scheme=https --threads=8 --trusted-proxy=127.0.0.1 --trusted-proxy-headers=x-forwarded-for --clear-untrusted-proxy-headers wsgi:app
```

Migration `4c1d7a90e2b6` adds tables and columns and removes no row. It can run while the previous version is still serving. Going back to `beb2ec387363` is refused if an invitation, or an account that has been erased, has left a link empty that the older version requires. After that point, recover by fixing forward or restoring a backup.

## HTTPS and the proxy

- Terminate TLS 1.2 or later at the proxy, and redirect HTTP to HTTPS.
- Keep the visitor's `Host` header. The site answers only to the host in `PUBLIC_URL` and refuses others with a 400. The one exception is `/health`, which also answers to `www.` plus that host and to `RENDER_EXTERNAL_HOSTNAME`, because Render checks it under those names.
- Redirect `www` to the host in `PUBLIC_URL` at the proxy. Render does this by itself when the root domain is the main one. The site ignores `X-Forwarded-Host` and `X-Forwarded-Proto`.
- Set `X-Forwarded-For` to the real client address, replacing whatever the visitor sent. Without the trusted proxy options in the command above, every visitor shares one address and one set of login limits.
- Listen on a private address only. Waitress must not be reachable from the internet.
- Leave the addresses below `/confirm/`, `/privacy/confirm/`, `/privacy/export/` and `/practice/attempts/` out of proxy logs, because they contain private links.
- Allow request bodies of up to 2 MB.

### Security headers

The site sends `Content-Security-Policy`, `Strict-Transport-Security` (one year, without subdomains), `X-Content-Type-Options`, `X-Frame-Options` and `Permissions-Policy`. The proxy must not remove or repeat them. The game has its own policy, which also allows WebAssembly and its exact built-in script. Keep scripts and `<style>` elements in static files, because pages block inline ones.

### Static files

Each script, style, font and image address contains a fingerprint of the file, such as `styles.css?v=1a2b3c4d5e6f`. Those responses may be cached for a year, and a changed file gets a new address. The exported game keeps plain addresses and is rechecked with an `ETag`.

Let the proxy compress and cache what the site sends under `/static/`. Serving the folder directly from disk would drop the headers above unless they are repeated there, including the separate policy for the game. The game download is about 25 MB.

## Scheduled work

Run this every five minutes from exactly one scheduler, using the site account.

```powershell
& $python -m flask --app wsgi portal maintenance
```

It erases again any account that a restored backup brought back, submits tests whose time has run out, removes guest attempts after 24 hours, applies the retention periods and sends waiting mail. It is safe to repeat. A failing step does not stop the others, but the command then exits with an error and names the step. Alert on that. Service health shows a warning if it has not run for an hour.

| Command | When to use it |
|---|---|
| `portal maintenance` | Every five minutes |
| `portal mail --watch` | Optional. A long-running worker that checks for mail every 15 seconds |
| `portal mail` | Send what is due now |
| `portal scrub` | Count marks in old audit entries and old activity rows. Add `--apply`, after a backup, to remove them |
| `portal erasures PATH` | Create or update the erasure list |
| `portal erasures PATH --apply` | After a restore, erase the listed accounts again |

## Email

A message is saved in the same transaction as its link, then sent straight away in the background. If the server stops or the provider is down, the message stays in PostgreSQL and is retried after 1, 5, 15, 60, 180 and 360 minutes, until its link expires. A refused address is not retried. Several workers can run without sending a message twice. If a worker stops at the exact moment of sending, a second copy with the same message ID is possible.

The private link is never stored. Finished rows keep the kind, time and result, without the address. Administrators see them under **Email delivery**, where a failed message can be sent again with a new link.

Before the beta, choose a provider, set up SPF, DKIM and DMARC for the sending domain, and test delivery to the common family and school providers. Password reset links last 30 minutes, account confirmation 24 hours and guardian links 7 days, so watch for slow delivery.

## Backups and restore

1. Back up at least daily with the backup account, encrypt the files and store them on another system with access logging.
2. Delete backups after `BACKUP_DAYS` (30, provisional). The site cannot delete them, so the backup system has to. The erasure list is kept one week longer than this.
3. Set `ERASURE_LEDGER` to a file that is **not** on the database's disk and not in its backups. Create it once with `portal erasures PATH`. Maintenance updates it from then on and stops with an error if it goes missing. The site logs a warning at startup if the setting is empty.
4. Back up `FLASK_SECRET_KEY` separately.

The list holds an account number, a date and a slow, salted code for each erased account, with no name. An erased account reaches the list the next time maintenance runs, so a disk lost within those few minutes could leave one out. Check **Privacy and data** for requests completed on the day of a loss.

```powershell
pg_dump --dbname="service=academy_backup" --format=custom --file=academy-backup.dump
pg_restore --list academy-backup.dump
```

To restore, use a new, empty database. Never restore over a live one.

1. Keep the site and the scheduler stopped, so that no old mail is sent and nobody sees an erased account.
2. Create an empty database, run `pg_restore --exit-on-error --no-owner --role=academy_owner --dbname=academy_restore academy-backup.dump`, and repeat the grants above if they are missing.
3. Point `DATABASE_URL` at it and run `portal erasures PATH --apply` with the current list. It reports how many accounts it erased again.
4. Repeat any withdrawal, correction or suspension made since the backup. The list covers deletions only.
5. Check the revision, row counts, a few results, school separation and `/health`. Then start the site.

This was rehearsed on a disposable server: an account erased after a backup returned with the restore and was erased again by step 3, and maintenance failed when the list was missing. Rehearse it on the real host, and agree how much data and time you can afford to lose.

## Health and monitoring

- `GET /health` runs one database query and returns `{"status": "ok"}`. Check it from outside every minute.
- Each request logs its endpoint, status and duration as JSON. Faults add the exception type and code location. Messages, addresses, answers and parameters are left out. Keep it that way in any tool that collects the logs, and choose how long logs are kept.
- Alert on: `/health` failing twice, any response above 499, `portal maintenance` failing or not running, failed mail, slow responses, disk space, database connections and certificate expiry.
- Look at **Service health** weekly. It shows the last maintenance run, waiting and failed mail, open privacy requests and recent faults.

## Load testing

Test on the production host before a wider launch, with invented accounts in a separate database. [measure_platform.py](../tests/measure_platform.py) measures queries and page time on one machine. It does not replace a test through the real proxy.

Cover a class of 30 starting a test together, steady autosaving by the largest number of students expected at once, a teacher opening progress for a full class, and several first downloads of the game on a slow connection. Watch p95 response time, database connections and errors. Each Waitress process here used 8 threads and handled about 40 saves a second on the development computer, which says little about another host.

## Automated checks

[checks.yml](../.github/workflows/checks.yml) runs on every push and pull request. It runs the test suite on SQLite, runs every migration up, down and up on PostgreSQL 17 followed by the same tests, and scans dependencies and code with `pip-audit` and Bandit. It uses GitHub's own runners, needs no secrets and never deploys. In the repository settings, require it before merging. The browser checks run locally and are not part of it.

## Before real people use the site

These can only be done on the production host or by people outside the code.

- [ ] Domain, certificate, proxy, firewall and automatic security updates
- [ ] The three database accounts, secrets in the secret store, and the migration
- [ ] Email provider and sending domain, with delivery tested
- [ ] Scheduler, and a deliberate failure to prove the alert works
- [ ] Encrypted backups that expire, the erasure list on another disk, and a rehearsed restore
- [ ] Outside monitoring, log retention and a named person who responds
- [ ] Load test through the real proxy
- [ ] Safari, Firefox, and physical phones and tablets
- [ ] Legal approval of the [privacy decisions](PLATFORM.md#decisions-that-need-approval), a real `PRIVACY_CONTACT`, then `NOTICE_APPROVED` in [policies.py](../app/platform/policies.py)
- [ ] An independent penetration test of the deployed site
