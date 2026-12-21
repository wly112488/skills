# Activity drafts

An organizer can save private activity details and reopen them before publication.

## Sub-features

- `draft-open` opens a new draft from the organizer area.
- `draft-save` persists editable details.
- `draft-reopen` verifies retention from the organizer's list.

## How to get to it (user POV)

- Sign in and open `我的` → `我的活动草稿与组织工具` → `创建活动`.
- Use `编辑草稿` on the saved item to reopen it.

## Driving it with the browser

Preconditions: Doctor is ready and a synthetic organizer is signed in. If the activity controls are gated, use the organization permissions and fixture setup in the current Social repository's `tests/flows/publication-lifecycle/http.test.js`.

- Open `创建活动`, set `活动标题` to `Social Verification Draft` and `集合地点` to `验证集合点`. Follow visible required fields for the current candidate.
- Click `保存草稿`. Record the actual draft write and response under `/api/drafts`.
- Return to the list and reopen via `编辑草稿`. Check the title and location. Use a read-only query or authenticated GET to confirm the persisted draft and verify that the public listing does not contain that draft.

## Gotchas

- Draft save is distinct from submission. Do not click an approval action to get the draft to appear in public.
- If controls or fixture permissions are missing, retain the actual blocked result.
