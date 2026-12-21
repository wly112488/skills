# Public communities

People can browse public communities. A synthetic signed-in owner can create a community and a different account can join it.

## Sub-features

- `community-search` finds a public community.
- `community-create` creates a public community and opens its detail.
- `community-join` persists membership for a separate account.

## How to get to it (user POV)

- Open `社区` and choose `公开社区`.
- A signed-in user enters the create form through `创建社区`.
- A member can reopen the joined community under `我的社区`.

## Driving it with the browser

Preconditions: Doctor is ready and two synthetic accounts are available. Use different browser contexts or explicit logout between roles.

- As owner, select `创建社区`. Fill `社区名称` with `Social Verification Community` and `社区介绍` with `浏览器验收`. Choose `公开：可在社区列表发现` when the visibility selector is displayed. Click `保存社区`; capture the real `POST /api/communities` and resulting detail.
- As the other account, enter the exact name in `搜索公开社区` and press Enter. Select the result. If it is open to join, use the visible join action and capture the actual `POST /api/communities/<id>/join`.
- Reopen the same community from `我的社区` and check the authenticated membership view under `/api/communities/<id>/membership`. Verify owner and member remain distinct.

## Gotchas

- A community requiring approval or an invitation uses a different path. Do not mark direct join verified from a pending request.
- Public list visibility alone proves neither membership nor owner authority.
