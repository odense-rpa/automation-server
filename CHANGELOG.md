# Changelog

All notable changes to the Automation Server project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.9.1] - 2026-12-17

Security release: rebuilds all images with patched OS packages. There are no application changes.

Upgrade notes:
- The proxy service now runs the `ats-frontend` image instead of `nginx`. Update `docker-compose.yml` as well as the image tags, then run `docker compose pull`. `nginx.conf` is unchanged.

### Security

- **Rebuilt images with patched OS packages**:
  - **openssl** (CVE-2026-107494, CVE-2026-124709): backend and worker now ship `3.5.10-1~deb13u1` (was `3.5.9-1~deb13u1`), and the frontend ships `3.5.10-r0` (was `3.5.9-r1`).
  - **glibc** (CVE-2026-136270): backend and worker now ship `2.41-12+deb13u6` (was `2.41-12+deb13u5`).
  - **shadow** (CVE-2026-150246): backend and worker now ship `1:4.17.5-0+deb13u1` (was `1:4.17.4-2+deb13u1`).
  - **dbus** (CVE-2026-143951): the worker now ships `1.16.6-0+deb13u1` (was `1.16.2-2`).
  - **busybox** (CVE-2026-140044, CVE-2026-38754): the frontend now ships a patched version (was `1.37.0-r31`). On arm64, the fix for CVE-2026-38754 depends on Alpine publishing `1.37.0-r33` or later for that architecture.
- **The proxy gets the same patches.** It ran the upstream `nginx` image, which is only patched when upstream rebuilds it. Running it from our frontend image also clears the libxml2 findings listed as known in 0.9.0.
- **Known upstream findings**: `postgres:17-alpine3.24` still includes a `gosu` built with Go 1.24.6 (see 0.9.0), and a busybox without the fixes above. The libxml2 findings listed in 0.9.0 are gone from the current image.

### Changed

- The frontend image, and with it the proxy, is built on `nginx:1.30.9-alpine` (was `1.30.8`).
- The proxy container now has a health check, inherited from the frontend image. It reports unhealthy if the frontend can't be reached through the proxy.

## [0.9.0] - 2026-11-30

Adds datastores and a reworked worker, and rebuilds all images with patched OS packages.

Upgrade notes:
- The worker no longer runs commands through a shell. Trigger parameters that use pipes, redirects, `&&` or `$VARIABLES` no longer work (see Changed).
- `GET /credentials` no longer returns passwords. Fetch a single credential to read its password.
- `docker-compose.yml` now pins the proxy and database images. Run `docker compose pull` when upgrading.

### Security

- **Rebuilt images with patched OS packages**:
  - **krb5** (CVE-2026-107364, CVE-2026-112315 to CVE-2026-112323, CVE-2026-118380, CVE-2026-119079, CVE-2026-71199, CVE-2026-71200): backend and worker now ship `1.21.3-5+deb13u2` (was `1.21.3-5+deb13u1`).
  - **zstd** (CVE-2026-124851): backend and worker now ship libzstd1 `1.5.7+dfsg-1+deb13u1` (was `1.5.7+dfsg-1`).
  - **nginx** (CVE-2026-113425, CVE-2026-121810, CVE-2026-123007, CVE-2026-123633 critical; CVE-2026-118899, CVE-2026-123634): the frontend now ships `1.30.8-r1` (was `1.30.6-r1`), and the proxy runs `nginx:1.30.8-alpine`.
  - **libxml2** (CVE-2026-11979, CVE-2026-86138 to CVE-2026-86140, CVE-2026-86142 to CVE-2026-86144): the frontend now ships `2.13.9-r5` (was `2.13.9-r2`).
- **Worker no longer logs the ATS token.** It was printed on every connection error.
- **Trigger parameters can no longer run shell commands.** The worker passes parameters to the automation as arguments, so shell syntax in them is no longer executed.
- **Credential passwords are only sent where they are needed.**
  - The credentials list no longer includes passwords, so opening the Credentials page no longer loads every password into the browser.
  - The edit form no longer prefills the password. Leaving it empty keeps the current one.
  - `GET /credentials/{id}` and `GET /credentials/by_name`, which workers and automations use, are unchanged.
- **Known upstream findings, not exploitable here**: these images don't have patched versions published yet.
  - `nginx:1.30.8-alpine` (proxy) ships libxml2 `2.13.9-r3`, with 6 HIGH findings. nginx only uses libxml2 in the XSLT module, which our `nginx.conf` doesn't load.
  - `postgres:17-alpine3.24` ships libxml2 `2.13.9-r2`, with 7 HIGH findings. It also includes a `gosu` built with Go 1.24.6, which has Go standard-library findings, one of them critical (CVE-2025-68121). `gosu` only runs at container start to drop root privileges. The database publishes no ports in production.

### Added

- **Datastores**: named JSON documents that automations use to keep state between runs (counters, last-seen markers, distribution tables).
  - They are read and written over `/datastores` by id or by name. Writing by name creates the datastore on first use.
  - Writes can pass `expected_version` and are refused with `409` if another run wrote in the meantime, so concurrent runs cannot silently overwrite each other.
  - Documents are encrypted at rest when `ENCRYPTION_KEY` is set, with the same status, re-encryption and startup checks as credentials.
  - The size limit per document is set with `DATASTORE_MAX_BYTES` (default 1 MB).
  - The web interface lists, creates, edits and deletes datastores. See the new Datastores guide.
- **Work item counts on the workqueue page**: shows counts per status (new, in progress, pending user, completed, failed), refreshed with the work items table. The counts come from the new endpoint `GET /workqueues/{id}/information`.
- **JSON viewer**: work item data and other JSON is shown as a collapsible tree.
  - The tree can expand or collapse everything, switch to raw JSON, and copy any value.
  - In table cells, JSON shows as a short "N properties" summary that opens the tree in a modal.
  - On the work item page, the data has its own collapsed card. Long log messages are clipped to three lines, with "show more".
- **Not-found pages**: unknown URLs show "Page not found". Missing or deleted processes, workqueues, sessions, credentials and work items show which item wasn't found, with a link back to its list, instead of a blank page.
- **Status badges**: session, work item and incident statuses show a text label as well as an icon and colour. In tables, the label appears as a tooltip.
- **`ATS_LOG_LEVEL`** for the worker container log (default `INFO`). `DEBUG` also shows the exact commands the worker runs.

### Changed

- **The worker runs commands without a shell.**
  - Trigger parameters are split like shell arguments (quotes are respected), but pipes, redirects, `&&` and `$VARIABLES` are no longer interpreted. Move that logic into the automation itself.
  - A session whose process no longer exists now fails instead of completing.
  - pip is only installed into the automation's environment for `requirements.txt` projects.
- **Worker logs are written for operators.**
  - The worker writes one line per phase, with timings.
  - Command output is only shown on failure, as a bounded tail.
  - Sessions fail with a readable reason, and kills by signal (e.g. the out-of-memory killer) are reported as such.
- **The backend image runs without uv**: it starts `alembic` and `uvicorn` directly from the prebuilt environment, so it no longer needs network access at startup. Custom entrypoints that call `uv run` must call the commands directly.
- **Pinned images in `docker-compose.yml`**:
  - The proxy uses `nginx:1.30.8-alpine`, and the frontend is built on the same image.
  - The database uses `postgres:17-alpine3.24`, which still receives Postgres 17 minor releases. Pinning the Alpine release keeps the ICU collation library from changing under an existing database.
- **API errors show the API's own message** instead of "Request failed with status code 409".
- **Tables**: the whole row is clickable, with a single link per row for keyboard and screen-reader users. Search and page state lasts for the browser session instead of persisting across restarts.
- Process and workqueue names are loaded once per page instead of once per table row. Deleted ones show "(deleted)" after their name.

### Fixed

- `docker-compose.yml` now passes `DATASTORE_MAX_BYTES` to the API and `ATS_LOG_LEVEL` to the workers. Before, setting them in `.env` had no effect.
- A failed create, save or delete of a process or workqueue no longer navigates away and loses the edit.
- Work item status updates wait for the server before reporting success.
- Deleting a trigger asks for confirmation, and a failed trigger save keeps the row in edit mode.
- Saving settings with an empty token field keeps the saved token instead of signing you out.
- Lists stop polling when you leave the page. Before, leaving early could keep a page polling forever.
- Copy buttons work on plain-HTTP intranets, where the browser clipboard API isn't available.
- The search clear button responds on every click.
- Dropdown menus are no longer clipped by cards or the bottom of the page.
- Accessibility: labelled form fields, search and pagination, and alerts that screen readers announce.

### Removed

- Adminer and the `tools` Compose profile from the development setup.

### Internal

- Removed the unused abstract repository and unit-of-work classes. Follow-ups: whether to keep the unit of work at all (#114), and making the session status update atomic (#115).
- The Image Scan workflow also scans the proxy image named in the release's `docker-compose.yml`.
- The backend test database uses the production image and collation (`postgres:17-alpine3.24`, ICU `da-DK`).
- CI checks formatting with `ruff format --check` for the backend and worker.
- The frontend API service sends all requests through one helper. List pages share paging and polling code.
- Removed the highlight.js dependency.

## [0.8.2] - 2026-11-14

Security rebuild of v0.8.1: no application code changes, images rebuilt to pick up patched OS packages.

### Security

- **CVE-2026-109518 (apt)**: backend and worker now ship apt and libapt-pkg7.0 `3.0.4` (was `3.0.3`).
- **CVE-2026-76844, CVE-2026-85091 (zlib)**: backend and worker now ship zlib1g `1:1.3.dfsg+really1.3.1-1+deb13u1` (was `1:1.3.dfsg+really1.3.1-1+b1`).
- **CVE-2026-125350, CVE-2026-87636, CVE-2026-9947 (libxslt)**: frontend now ships libxslt `1.1.43-r4` (was `1.1.43-r3`).

### Fixed

- **Worker image build**: install `libatomic1`, which the Node driver bundled with current Playwright releases needs. Without it, `playwright install-deps` fails with `libatomic.so.1: cannot open shared object file`.

## [0.8.1] - 2026-11-03

### Security

- **CVE-2026-111497 (brotli)**: rebuilt images with patched brotli libraries. Backend and worker now ship libbrotli1 `1.1.0-2+deb13u1` (was `1.1.0-2+b7`); frontend ships brotli-libs `1.2.1-r0` (was `1.2.0-r1`). The frontend and backend Dockerfiles now upgrade OS packages at build time (`apk upgrade` / `apt-get upgrade`), as the worker already did, so fixes land even when the upstream base image has not been republished yet.
- **CVE-2026-111497 in the backend Python environment**: the backend image shipped its dev dependency group (locust, pytest, ruff, docker), including the PyPI `brotli` 1.2.0 package affected by the same CVE. The image now installs with `uv sync --no-dev` and sets `UV_NO_DEV=1` so `uv run` does not reinstall them at startup. `brotli` is also bumped to 1.2.1 in the dev lock file.
- **pip removed from backend and worker images**: the system pip from the Python base image vendored vulnerable copies of urllib3 (CVE-2026-97687, CVE-2026-97689), msgpack (CVE-2026-114613, GHSA-6v7p-g79w-8964) and setuptools (CVE-2025-47273). Neither image uses system pip at runtime; worker automations still get pip inside their own venvs via `ensurepip`.

## [0.8.0] - 2026-10-21

### Security

- **eMudhra / emSign CA compromise response** (GHSA-6q48-6c7w-9gw2, GHSA-hq85-5cpj-mr62, [f837c3b](https://github.com/odense-rpa/automation-server/commit/f837c3b)). Eight eMudhra intermediate CA certificates chaining to `emSign ECC Root CA - G3` had weak private keys; anything that bundles its own CA store trusted them until updated:
  - Backend and worker: certifi 2026.6.17 → 2026.10.19 (drops the affected root; used by `requests`, `httpx` and `urllib3`)
  - Docker images: uv 0.11.28 → 0.13.4 (uv verifies TLS against its own vendored `webpki-root-certs`; 0.13.4 removes the root)
- Backend dependency refresh: cryptography 49.0.0 → 50.0.2, fastapi 0.139.0 → 0.156.4 (starlette 1.3.1 → 1.9.0), urllib3 2.7.0 → 2.8.0, pydantic 2.13.4 → 2.14.1, asyncpg 0.31.0 → 0.32.0, alembic 1.18.5 → 1.20.0, uvicorn 0.50.2 → 0.54.0
- Worker dependency refresh: gitpython 3.1.50 → 3.2.1, urllib3 2.7.0 → 2.8.0, pydantic 2.13.4 → 2.14.1
- Frontend: `npm audit fix` and semver-compatible updates (vue 3.4.26 → 3.5.44, vue-router 4.3.2 → 4.6.4, pinia 2.1.7 → 2.3.1, axios 1.18.1 → 1.20.0, postcss 8.5.16 → 8.5.31 fixing GHSA-fxqj-rqcc-2cmp / GHSA-r28c-9q8g-f849, source-map-js DoS GHSA-68fv-2mgg-jv7q); no production-dependency advisories remain

### Added

- **Dashboard incident bulk actions**: dismiss the current page or the selected incidents, grouped in a dropdown next to the list ([0d52168](https://github.com/odense-rpa/automation-server/commit/0d52168), [bcf6903](https://github.com/odense-rpa/automation-server/commit/bcf6903), [e63d950](https://github.com/odense-rpa/automation-server/commit/e63d950))
- **Dashboard incident page size selector**, placed next to the paging controls ([0e55ba2](https://github.com/odense-rpa/automation-server/commit/0e55ba2), [181844d](https://github.com/odense-rpa/automation-server/commit/181844d))

### Fixed

- `.env.example` now defaults `ATS_CAPABILITIES` to empty instead of a built-in capability ([18d8bf6](https://github.com/odense-rpa/automation-server/commit/18d8bf6))

### Internal

- Backend now declares `sqlmodel<0.0.40` and `sqlalchemy<2.1` explicitly. sqlmodel ≥0.0.40 rejects naive datetimes and SQLAlchemy 2.1 resolves bare `postgresql://` URLs to psycopg 3 instead of psycopg2; both need a dedicated migration before upgrading.
- Worker ruff configuration pinned to `select = ["F", "I"]` to match the backend (ruff 0.17 widened its default rule set); import order fixed accordingly.
- README shows a custom worker capability example instead of the built-in playwright one ([6b47e75](https://github.com/odense-rpa/automation-server/commit/6b47e75))

### Upgrade notes

- **Rebuild and redeploy all images.** The certifi and uv fixes only take effect in freshly built images; running containers keep trusting the compromised emSign root until replaced. Rebuilding also picks up the base images' updated OS `ca-certificates` packages.
- Local developer machines need uv ≥ 0.13.4 as well.

---

## [0.7.0] - 2026-09-16

### Security

- **Credential encryption at rest**: `Credential.username` and `Credential.password` are now encrypted when `ENCRYPTION_KEY` is set. Encryption status is surfaced in the UI, with a one-shot `POST /credentials/reencrypt` to bring existing plaintext credentials under encryption, and a clear error message when a credential can't be read because the key changed or was lost ([26c2056](https://github.com/odense-rpa/automation-server/commit/26c2056), [f154e60](https://github.com/odense-rpa/automation-server/commit/f154e60), [f59202e](https://github.com/odense-rpa/automation-server/commit/f59202e))
- **Configurable CORS**: origins are no longer wide open by default. `CORS_ALLOW_ORIGINS` now controls the allow-list, defaulting to same-origin only ([f3ceabe](https://github.com/odense-rpa/automation-server/commit/f3ceabe))
- **Auth-bypass guard**: the server now logs a throttled warning when the access token table is empty (auth effectively open), and refuses to delete the last active access token ([55c8884](https://github.com/odense-rpa/automation-server/commit/55c8884)); the frontend surfaces the API's error detail when that deletion is refused ([f203295](https://github.com/odense-rpa/automation-server/commit/f203295))

### Added

- **Workqueue auto-clean**: workqueues can now be configured to automatically delete old, terminal workitems after a configurable age, surfaced on both the workqueue overview and detail views ([51aa3f9](https://github.com/odense-rpa/automation-server/commit/51aa3f9), [11fc5ae](https://github.com/odense-rpa/automation-server/commit/11fc5ae), [d8b5800](https://github.com/odense-rpa/automation-server/commit/d8b5800))
- **`git_options` field** for processes, giving control over git clone behavior ([6ff1ae9](https://github.com/odense-rpa/automation-server/commit/6ff1ae9))

### Changed

- **Frontend signs out on 401** instead of failing every subsequent call with a stale token ([2f17992](https://github.com/odense-rpa/automation-server/commit/2f17992))
- Auth warning moved next to the dark mode toggle in the navigation bar ([a3b786c](https://github.com/odense-rpa/automation-server/commit/a3b786c))
- **Docker healthcheck now checks readiness, not just liveness**: `/health/ready` returns 503 when the database is unreachable, so containers correctly report unhealthy on DB loss ([c4c8bbc](https://github.com/odense-rpa/automation-server/commit/c4c8bbc))

### Fixed

- **Scheduler dispatches processes with empty requirements** to any available resource instead of leaving their sessions stuck in NEW forever; the worker now fails loudly on an unsupported `target_type` instead of silently no-oping ([b8b92ca](https://github.com/odense-rpa/automation-server/commit/b8b92ca))
- **Models aligned with the hand-written schema** so `alembic --autogenerate` no longer proposes destructive migrations ([68bc577](https://github.com/odense-rpa/automation-server/commit/68bc577))
- Worker shutdown no longer raises if the ping thread never started ([7f95542](https://github.com/odense-rpa/automation-server/commit/7f95542))
- `bump-version.sh` now syncs the frontend lockfile, preventing version drift on release ([31ba7bf](https://github.com/odense-rpa/automation-server/commit/31ba7bf), [0ab3aec](https://github.com/odense-rpa/automation-server/commit/0ab3aec), [67c828b](https://github.com/odense-rpa/automation-server/commit/67c828b))

### Internal

- Removed dead code: `SystemLog` model and table, `password_salt` setting, stale `backend/env.example` ([71bdf55](https://github.com/odense-rpa/automation-server/commit/71bdf55))
- CI now lints the worker package ([d1b55b5](https://github.com/odense-rpa/automation-server/commit/d1b55b5))
- Nightly prerelease build now points at `main` instead of the retired development branch ([8d8b03a](https://github.com/odense-rpa/automation-server/commit/8d8b03a))
- Removed `release.sh`; release steps are now PR-based and documented in `CLAUDE.md` ([772b415](https://github.com/odense-rpa/automation-server/commit/772b415))
- Added an opt-in Claude Code skill for administering Automation Server over its REST API ([95769f2](https://github.com/odense-rpa/automation-server/commit/95769f2))
- README now links the integrations directory ([0a385aa](https://github.com/odense-rpa/automation-server/commit/0a385aa))

### Upgrade notes

- **CORS defaults to deny-all.** If the frontend is served from a different origin than the API (a non-default deployment topology), set `CORS_ALLOW_ORIGINS` (comma-separated origins, or `*` to restore the previous wide-open behavior) or cross-origin requests will fail silently in the browser.
- **Processes with blank `requirements` now dispatch to any resource.** Previously these sessions sat in NEW forever. If any process relies on a blank requirements field as an unintentional off switch, set explicit requirements before upgrading.
- **The unused `systemlog` table is dropped** by this release's migration. It was never written to, but any external tooling reading it directly will break.
- **`ENCRYPTION_KEY` is irreversible once set** — there is no key rotation yet. Back up the key before enabling it; losing it makes every encrypted credential unreadable.
- **Healthcheck endpoint moved to `/health/ready`** and now returns 503 when the database is unreachable. External monitors or orchestration expecting an always-200 healthcheck need updating; `depends_on: service_healthy` consumers (e.g. the worker) will now correctly wait for the database.
- **Deleting the last active access token now returns 409.** Scripts that delete-then-recreate a token must create the replacement first.

---

## [0.4.1] - 2026-07-08

### Security

- **Dependency upgrades across all components** patching ~135 advisories rooted in stale lockfiles ([344b99b](https://github.com/odense-rpa/automation-server/commit/344b99b)):
  - Backend: h11 0.16.0 (request smuggling, CVE-2025-43859), python-multipart 0.0.32 (arbitrary file write, CVE-2026-24486), starlette 1.3.1 via FastAPI 0.139.0 (7 CVEs), urllib3 2.7.0 (decompression-bomb DoS)
  - Worker: gitpython 3.1.50 (4 RCE-class CVEs in clone/config paths), urllib3 2.7.0, requests 2.34.2
  - Frontend: axios 1.16.x (25 advisories), form-data boundary randomness fix (critical), vite 5.4.21, tar chain
  - Website: shell-quote 1.9.0 (command injection), babel/fast-uri/ws updates
- **Docker base images**: node 20 (EOL) → 24, nginx 1.25 → 1.30, uv image pinned to 0.11.28 (was `:latest`); `.env*` excluded from worker image via `.dockerignore`

### Internal

- Migrated to trunk-based development: `main` is the only long-lived branch, protected with required CI checks; releases are marked by `v*` tags
- Added CI workflow running backend tests/lint and frontend lint/build on all pull requests
- Added nightly Docker build workflow

---

## [0.4.0] - 2026-05-20

### Changed

- **Full async I/O migration**: All database sessions, repositories, services, API endpoints, and the scheduler now use `async`/`await`. The database engine is replaced with `asyncpg`-backed `AsyncSession`; `AbstractUnitOfWork` is now an async context manager. This eliminates thread-blocking DB calls and reduces latency under concurrent load.
- **Async scheduler**: The automation scheduler loop runs entirely async, using `AsyncSession` directly rather than wrapping a sync session generator.
- **Async test suite**: All API and service tests ported to `pytest-asyncio` with `AsyncClient`.

### Added

- **Locust benchmark harness** (`backend/benchmarks/`): load-test scripts and seed data for comparing async vs sync throughput. Run with `locust -f backend/benchmarks/locustfile.py`.

### Fixed

- `release.sh` branch guard updated from `master` to `main`.

### Internal

- Added `asyncpg>=0.30.0` runtime dependency.
- Added `locust>=2.0` and `ruff>=0.9.0` as dev dependencies.
- Sync `engine` retained solely for Alembic migrations; application uses `async_engine`.

---

## [0.3.1] - 2026-04-15

### Added

- **Copy buttons in workitem views**: `JsonView`, `WorkitemInfo`, and `WorkItemRow` components now include copy-to-clipboard buttons for JSON data and workitem references ([19a9004](https://github.com/odense-rpa/automation-server/commit/19a9004))
- **Documentation website**: New Docusaurus-based documentation site in `website/` with structured sections for getting started, architecture, and guides ([b1dd1bc](https://github.com/odense-rpa/automation-server/commit/b1dd1bc))
- **Docs deploy workflow**: GitHub Actions workflow to automatically deploy the documentation site ([deploy-docs.yml](https://github.com/odense-rpa/automation-server/blob/development/.github/workflows/deploy-docs.yml))

### Changed

- **Incident age filtering**: Incident creation now filters failed sessions by age — only recent failures trigger new incidents, preventing historical sessions from generating noise ([6ce8c14](https://github.com/odense-rpa/automation-server/commit/6ce8c14), [57f470f](https://github.com/odense-rpa/automation-server/commit/57f470f))
- **Workitem JSON display**: Improved layout and column handling in `JsonView`, `WorkitemInfo`, and `WorkitemsTable` components ([26063ba](https://github.com/odense-rpa/automation-server/commit/26063ba))
- **Documentation restructured**: Docs reorganized into `getting-started/`, `architecture/`, and `guides/` sections; obsolete pages removed ([98a360f](https://github.com/odense-rpa/automation-server/commit/98a360f), [ef69a71](https://github.com/odense-rpa/automation-server/commit/ef69a71))

### Testing

- Added age-based session filtering tests for incident creation in `test_incidents.py` ([57f470f](https://github.com/odense-rpa/automation-server/commit/57f470f))

---

## [0.3.0] - 2026-03-30

### Added

- **Incident management**: Failed sessions automatically create incidents. Incidents can be resolved, dismissed individually or in bulk, and viewed on the dashboard. Includes full API, service, repository, and frontend component ([20720f0](https://github.com/odense-rpa/automation-server/commit/20720f0), [26d69cf](https://github.com/odense-rpa/automation-server/commit/26d69cf), [13d738d](https://github.com/odense-rpa/automation-server/commit/13d738d), [999225b](https://github.com/odense-rpa/automation-server/commit/999225b))
- **Process activity summary**: Dashboard component and API endpoint showing session counts (completed/failed/in-progress/new) per process over a configurable time window ([994126a](https://github.com/odense-rpa/automation-server/commit/994126a), [08f721b](https://github.com/odense-rpa/automation-server/commit/08f721b))
- **Sessions view**: Dedicated page for browsing sessions with search and pagination ([c20dd3c](https://github.com/odense-rpa/automation-server/commit/c20dd3c))
- **Workqueue detail view**: Read-only workqueue detail page split from the edit view ([03e998e](https://github.com/odense-rpa/automation-server/commit/03e998e))
- **Workqueue lookup by name**: New API endpoint `GET /workqueues/by_name/{name}` ([5382db5](https://github.com/odense-rpa/automation-server/commit/5382db5))
- **Light/dark mode**: Toggle added to navigation with custom "automation" DaisyUI theme ([c8ff840](https://github.com/odense-rpa/automation-server/commit/c8ff840), [7811f90](https://github.com/odense-rpa/automation-server/commit/7811f90))
- **Optional message on work item status update**: `WorkItemStatusUpdate` schema accepts an optional `message` field
- **Playwright browser installation in runner**: Python runner installs Playwright browsers at runtime ([d0786b7](https://github.com/odense-rpa/automation-server/commit/d0786b7))
- **Release and version bump scripts**: `scripts/release.sh` and `scripts/bump-version.sh` for managing releases ([e1af60f](https://github.com/odense-rpa/automation-server/commit/e1af60f))

### Changed

- **Dashboard layout**: Incidents list at the top, process activity summary replaces the session list
- **Credentials**: Refactored from modal-based to dedicated create/edit views following the list→edit pattern ([f81fbed](https://github.com/odense-rpa/automation-server/commit/f81fbed))
- **Search and pagination**: Extracted into a reusable `SearchInput` component and a `tableStateStore` (Pinia) that persists state across views ([d47690d](https://github.com/odense-rpa/automation-server/commit/d47690d), [27027be](https://github.com/odense-rpa/automation-server/commit/27027be))
- **Workqueue information endpoint**: Replaced N+1 per-queue count queries with a single batch query; added composite index on `(workqueue_id, status)` ([7f4905b](https://github.com/odense-rpa/automation-server/commit/7f4905b))
- **Workqueues and credentials sorted server-side** by name ([3fc00b2](https://github.com/odense-rpa/automation-server/commit/3fc00b2))
- **Process creation**: Redirects to edit view after creation ([a3edc88](https://github.com/odense-rpa/automation-server/commit/a3edc88))
- **AlertFlasher**: Relocated to bottom-right of screen
- **Favicon**: Replaced `.ico` with `.svg`
- **Version**: Read dynamically via `importlib.metadata`; handles missing package gracefully ([cd4bb13](https://github.com/odense-rpa/automation-server/commit/cd4bb13))
- **Auto-refresh interval**: Changed to 15 seconds ([0539639](https://github.com/odense-rpa/automation-server/commit/0539639))
- **Worker Docker setup**: Simplified to single stage; Playwright installation moved into the runner ([a7754c9](https://github.com/odense-rpa/automation-server/commit/a7754c9))
- **Docker Compose**: Split into production base (`docker-compose.yml`) and development override (`docker-compose.override.yml`). Production uses pre-built GHCR images; development builds locally with hot-reload and volume mounts ([072e8dd](https://github.com/odense-rpa/automation-server/commit/072e8dd))
- **PostgreSQL**: Configured with ICU locale (`da-DK`) for correct collation on new installations

### Fixed

- Fix #3: Clone git repositories with `--recurse-submodules` ([15f4f1b](https://github.com/odense-rpa/automation-server/commit/15f4f1b))
- Fix #8: Configurable time window on Up Next display ([fc3328b](https://github.com/odense-rpa/automation-server/commit/fc3328b))
- Fix #12: Auto-focus parameters input on open, trigger session on Enter, show parameter suggestions ([cc2d661](https://github.com/odense-rpa/automation-server/commit/cc2d661))
- Session search now filters on status in addition to process name ([d54d3fa](https://github.com/odense-rpa/automation-server/commit/d54d3fa))

### Testing

- Added `test_incidents.py` with comprehensive incident lifecycle coverage
- Added workqueue by-name lookup tests to `test_workqueue.py`

---

## [0.2.0] - 2025-07-25

### Added

- **Upcoming executions**: View upcoming scheduled executions with API and UI component ([4f59257](https://github.com/odense-rpa/automation-server/commit/4f59257), [d83e9fd](https://github.com/odense-rpa/automation-server/commit/d83e9fd))
- **Work duration tracking**: WorkItem model tracks work duration with tests ([243f00a](https://github.com/odense-rpa/automation-server/commit/243f00a), [03a9d94](https://github.com/odense-rpa/automation-server/commit/03a9d94))
- **Session parameters**: Optional parameters input for session creation in InstantSchedule ([11ea9fb](https://github.com/odense-rpa/automation-server/commit/11ea9fb))
- **Trigger deduplication**: Prevents multiple trigger activations within the same minute ([8c31b17](https://github.com/odense-rpa/automation-server/commit/8c31b17))
- **Work item reference API**: Endpoint to retrieve work items by reference with optional status filter ([27d2c6f](https://github.com/odense-rpa/automation-server/commit/27d2c6f), [33672fc](https://github.com/odense-rpa/automation-server/commit/33672fc))
- **Health check endpoints**: Integrated into FastAPI application ([fa668fd](https://github.com/odense-rpa/automation-server/commit/fa668fd))
- **Audit logging**: Refactored session logging to audit logging with new schema ([5ff9a35](https://github.com/odense-rpa/automation-server/commit/5ff9a35), [b9ce07e](https://github.com/odense-rpa/automation-server/commit/b9ce07e), [727e8e1](https://github.com/odense-rpa/automation-server/commit/727e8e1))
- **Docker release workflow**: Automated image building and pushing ([6240b75](https://github.com/odense-rpa/automation-server/commit/6240b75))
- **Playwright Docker support**: Compose and Docker configuration for Playwright workers ([7c0a63b](https://github.com/odense-rpa/automation-server/commit/7c0a63b))
- **Testing infrastructure**: Docker PostgreSQL container fixture for integration tests ([4a42787](https://github.com/odense-rpa/automation-server/commit/4a42787))
- **Delete workqueue**: Added delete workqueue functionality to the frontend ([4f25702](https://github.com/odense-rpa/automation-server/commit/4f25702))
- **CLAUDE.md**: Project guidance and development instructions ([054e578](https://github.com/odense-rpa/automation-server/commit/054e578))

### Changed

- **Scheduler**: Refactored to modular architecture using the Strategy pattern with date, cron, and workqueue trigger processors ([da6b972](https://github.com/odense-rpa/automation-server/commit/da6b972), [7df783e](https://github.com/odense-rpa/automation-server/commit/7df783e), [ac195f3](https://github.com/odense-rpa/automation-server/commit/ac195f3))
- **CronSim**: Migrated to CronSim for cron expression handling ([ec7d362](https://github.com/odense-rpa/automation-server/commit/ec7d362))
- **Worker Dockerfile**: Multi-stage build with Playwright stage ([52b4052](https://github.com/odense-rpa/automation-server/commit/52b4052))
- **Docker Compose**: Uses pre-built images; API URL configurable via environment variable ([c9f0101](https://github.com/odense-rpa/automation-server/commit/c9f0101), [a5d014c](https://github.com/odense-rpa/automation-server/commit/a5d014c))
- **Alphabetical sorting**: Lists and tables sorted alphabetically ([6d4a049](https://github.com/odense-rpa/automation-server/commit/6d4a049))
- **Active route highlighting**: Navigation highlights the current route ([90354ee](https://github.com/odense-rpa/automation-server/commit/90354ee))
- **Work item concurrency**: `get_next_workitem` uses `skip_locked` for better concurrency ([04bf0ef](https://github.com/odense-rpa/automation-server/commit/04bf0ef))
- **Schemas**: Data types use `Dict` instead of `str` ([8389641](https://github.com/odense-rpa/automation-server/commit/8389641))

### Fixed

- Token list no longer sorted, preserving original order ([9727d65](https://github.com/odense-rpa/automation-server/commit/9727d65))
- Case-insensitive session log search; pagination improvements ([40b54f2](https://github.com/odense-rpa/automation-server/commit/40b54f2), [51cf9f3](https://github.com/odense-rpa/automation-server/commit/51cf9f3))
- `scalar_one` query result handling ([d06f88d](https://github.com/odense-rpa/automation-server/commit/d06f88d))
- Paginated workitem count ([e9cc2c8](https://github.com/odense-rpa/automation-server/commit/e9cc2c8))
- JSON handling in credential create/edit components ([9e007fe](https://github.com/odense-rpa/automation-server/commit/9e007fe))
- Form fields use `null` instead of `0` for empty state ([3e699ce](https://github.com/odense-rpa/automation-server/commit/3e699ce))
- Docker entrypoint script ([fdc6534](https://github.com/odense-rpa/automation-server/commit/fdc6534))
- API docs URL when running in Docker ([0d40ab8](https://github.com/odense-rpa/automation-server/commit/0d40ab8))

### Testing

- Validation tests for workitem update endpoint ([b31b20f](https://github.com/odense-rpa/automation-server/commit/b31b20f))
- Pagination tests for workitems with and without search ([9e427c4](https://github.com/odense-rpa/automation-server/commit/9e427c4))

---

## [0.1.0] - 2025-05-19

### Initial Release

- Core automation server functionality
- Basic Docker Compose setup for development
- Foundation for web-based automation management