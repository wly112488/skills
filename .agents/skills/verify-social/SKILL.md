---
name: verify-social
description: Drive and verify Social's real Flutter Web UI against the Node.js API and isolated PostgreSQL. Use to reproduce a user journey, check a fixed candidate, and save browser, HTTP and database evidence.
---

# Verify Social

Read [the feature map](features/README.md). The primary drive surface is the Social Flutter client, using its real Web build for repeatable local verification. Android, iOS and the mini program are separate surfaces. A Web pass covers the exercised browser journey only.

## Launch

Run from the Social root in WSL or Linux as a regular user. The runner needs Node 24, installed repository npm dependencies, Flutter with its Web and pub caches populated, PostgreSQL 17+ binaries, and Chrome or Chromium with its runtime libraries. Set `PG_BIN` to the PostgreSQL bin directory. When using a portable PostgreSQL or Chromium package, set the appropriate `LD_LIBRARY_PATH` for that invocation. The runner creates an empty PostgreSQL cluster and uses the real migration entry point.

Prepare an isolated build from the actual candidate files. If the candidate is under active edits, first use a stable checkout or coordinate a snapshot with the owner.

```bash
root=$(git rev-parse --show-toplevel)
skill="$HOME/.agents/skills/verify-social"
run=$(mktemp -d "$root/.social-local/verify-social.XXXXXXXX")
mkdir -p "$run/app/clients/flutter" "$run/evidence"
cp "$root/package.json" "$root/package-lock.json" "$run/app/"
rsync -a "$root/src" "$root/scripts" "$run/app/"
rsync -a --exclude=/build --exclude=/.dart_tool --exclude=/.idea \
  --exclude=/.flutter-plugins-dependencies "$root/clients/flutter/" "$run/app/clients/flutter/"
ln -s "$root/node_modules" "$run/app/node_modules"
git -C "$root" rev-parse HEAD >"$run/evidence/head"
(cd "$run/app" && find src clients/flutter/lib clients/flutter/web scripts -type f -print0 |
  sort -z | xargs -0 sha256sum) >"$run/evidence/source.sha256"
(cd "$run/app/clients/flutter" && flutter pub get --offline &&
  flutter build web --no-pub --csp --no-web-resources-cdn) >"$run/evidence/build.log" 2>&1
"$skill/local.sh" launch "$run"
```

Keep the final command in a dedicated terminal. Its server binds to a kernel-assigned loopback port. Once `evidence/server.log` contains the local URL, run Doctor from another terminal. The identity journey creates its own account through the user-facing registration screen. Other journeys require the preconditions in the feature map. Stop if the required PostgreSQL or browser runtime cannot be made available.

## Doctor

```bash
"$skill/local.sh" doctor "$run"
```

Require `READY` with the expected port and JS digest. The check validates the owned Node PID's working directory, real database-backed health, same-origin build digest, and disabled media upload. The browser identity journey then proves real authentication and logout. Whenever the candidate, port, server or fixture identity changes, run Doctor again.

## Drive

The automated identity journey uses a fresh headless Chromium context and the actual Flutter semantic controls. Set `CHROMIUM_BIN` to an absolute Chromium or Chrome binary and `PLAYWRIGHT_ENTRY` to the absolute installed `playwright-core/index.js`. Playwright can be installed outside the tracked repository, for example with `npm install --prefix "$run/browser-tools" --no-audit --no-fund playwright-core@1.64.1`.

```bash
"$skill/local.sh" doctor "$run"
"$skill/identity.mjs" "$run" >"$run/evidence/identity-run.log" 2>&1
```

For another journey use the named controls in its feature file with a browser in a separate context. Enable Flutter accessibility via the browser's `flt-semantics-placeholder` before finding controls by accessible name. Start from the `READY` URL and take before/action/after evidence. Use a new run per journey. If a prerequisite is absent, report the attempted entry and the actual blocker.

## Evidence

Runtime evidence lives in `$run/evidence`, outside Git. Keep the exact source fingerprint, build digest, scenario, visible action and resulting state, HTTP method/path/status, and a read-only PostgreSQL check for mutations. The identity driver keeps synthetic secrets, session tokens and raw account records out of the evidence. Its browser aborts and reports off-origin requests. Capture only necessary screens. Follow the formal acceptance rules in `product/verification/README.md` in the current Social repository.

Execute the actions through the UI. Use HTTP and SQL as a second view of the resulting state. Existing fixture APIs may prepare prerequisites in the isolated instance. A fixture cannot stand in for the action being verified. Keep real payment, push, production upload and other provider credentials outside the process.

## Cleanup

Stop your dedicated launcher with Ctrl-C. The launcher stops its own HTTP process and PostgreSQL data directory, removes live secrets, and preserves evidence. Chromium in the identity helper closes in its own process. Close a manual browser context you opened. Use the recorded port to confirm the instance is gone and check the recorded evidence files still exist. Remove the disposable candidate copy and its tool downloads when finished. Keep `$run/evidence`.

## Helpers

- `local.sh launch <run>` starts the loopback PostgreSQL and Node stack and waits until it is stopped.
- `local.sh doctor <run>` is the non-mutating runtime and candidate check.
- `identity.mjs <run>` drives the Web account journey and validates the PostgreSQL changes.
