# Discovery and free registration

A visitor can find a published activity and read its details. A signed-in account can register for an available free activity and find it again under their own registrations.

## Sub-features

- `discover-filter` narrows the listing by entered text and restores it when cleared.
- `discover-detail` opens the exact published result.
- `register-free` confirms a free place and finds the activity under `我的报名`.

## How to get to it (user POV)

- Open `发现`, enter a keyword, and select `筛选活动`.
- Select the matching activity card. For the participation journey, sign in and choose `确认报名` when the activity is eligible.
- Reopen it via `我的` → `我的报名`.

## Driving it with the browser

Preconditions: Doctor is ready. Prepare one approved future free activity titled `Social Verification Walk` with available capacity and a separate synthetic participant. Use the setup sequence in the current Social repository's `tests/flows/publication-lifecycle/http.test.js` for grants, draft submission and approval.

- In `搜索活动、主题或地点`, enter `Social Verification Walk`; select `筛选活动`. Capture the actual `GET /api/activities` filter and click the returned card.
- Confirm the detail shows the same title, time, and place as the published snapshot.
- As participant, choose `确认报名` and complete the visible prompts. Capture the resulting `POST /api/activities/<id>/register`, then reopen the registered activity under `我的报名`. Confirm the registration identity and state against the isolated server.
- Return to `发现` and click `清空筛选` when checking the clear behavior. Verify that the public request omits the prior keyword.

## Gotchas

- An empty list is valid with no fixture. It cannot prove successful search, navigation or registration.
- Waitlist and paid activity have different contracts. Use this recipe only for an available free place.
