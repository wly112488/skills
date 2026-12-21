# Account and session

A visitor can create an account or sign into an existing one, inspect their own profile and sign out.

## Sub-features

- `identity-register` creates a synthetic account and opens an active session.
- `identity-login` returns to the same account after signing out.
- `identity-logout` shows the guest UI and removes the active session.

## How to get to it (user POV)

- On the discovery page, choose `登录 / 注册`, then choose `没有账号，注册` to create a new account.
- Use the same entry and `登录` for a returning account.
- Open `我的` and choose `退出登录`.
- Contextual sign-in prompts also appear on protected actions, such as `登录后报名或感兴趣` on activity detail. Drive that entry separately when proving its behavior.

## Driving it with Playwright

Preconditions: Doctor is ready and the isolated PostgreSQL database is empty.

- Run `"$skill/identity.mjs" "$run"` using the browser dependencies in the skill.
- The driver fills `账号名`, `密码` and `昵称（可选）`. Clicking `注册并登录` must return HTTP 201 and display the chosen nickname in `我的`. The account and one active session must exist.
- It clicks `退出登录`, confirms that session is gone, opens the login dialog and submits the same synthetic credentials. Verify HTTP 200, the same account, and one new active session.
- A second logout confirms the final guest view and zero sessions. Open `identity.json` and the four screenshots under `$run/evidence`.

## Gotchas

- A newly opened tab can be logged out. This journey signs out and signs back in as explicit actions.
- Treat the header nickname alone as insufficient. Require profile and PostgreSQL evidence.
