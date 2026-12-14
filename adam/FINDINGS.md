# Adam — FINDINGS（候補ログ）

エンゲージメント種別: **Bug bounty**（`adam.new/bug-bounty`）。  
Level 3 + R1–R3 を満たすまで **提出候補にしない**。

---

## ベースライン（観測済み・脆弱性ではない）

| 日時 | 観測 | 解釈 |
|---|---|---|
| 2026-12-14 | Enterprise API・MCP が未認証 401 | 匿名読取の単純パスは塞がれている（認証後の BOLA は未検証） |
| 2026-12-14 | OAuth AS メタデータが `adam.new/.well-known/*` で 200 | 設計情報の公開。単体では賞金対象外の可能性大 |
| 2026-12-14 | ブラウザセッション（WS `dannyshine`）で `GET https://api.adam.new/tasks/{ownId}` → 200（~134–170KB） | Web 用 API は `/v1` ではなく Cookie セッション経路 |
| 2026-12-14 | 同一 ownId で `?teamSlug=dannyshine` / 存在しない slug / 省略 → いずれも 200・同一サイズ。JSON 内 `teamSlug` は常に `dannyshine` | **自タスク限り** `teamSlug` はルーティング用で認可境界ではなさそう（他ユーザー ID 未検証） |
| 2026-12-14 | ランダム UUID `00000000-0000-0000-0000-000000000001` → **400**（404 ではない） | 存在しないタスクは拒否。列挙の手掛かりは要別観測 |
| 2026-12-14 | ブラウザ Cookie で `GET api.adam.new/v1/tasks/{id}` → 401 | Enterprise 鍵パスと Web セッションは分離 |
| 2026-12-14 | `GET /tasks/{id}/share` 等の素朴なパス → 404 | 共有状態は別 RPC/埋め込みの可能性 |
| 2026-12-14 | **2アカウント** A=`dannyshine` / B=`itpro`（新規 WS）。B タスク `b3ce85a0-…` にマーカー `bb-idor-test-B` | ユーザー承認済み・自分データのみ |
| 2026-12-14 | B→A `GET /tasks/{A}` → **404**；A→B 同 → **404**（`teamSlug` 付与でも同様） | クロステナント **タスク本文 IDOR は陰性**（記録: `state/cross-tenant-idor-2026-12-14.json`） |
| 2026-12-14 | A セッションで `billing/itpro/overview`・`projects?teamSlug=itpro`・`tasks?teamSlug=itpro` → **404 Team not found** | slug ベースの他 WS 一覧/課金も今回の経路では不可 |
| 2026-12-14 | 自タスクで `?teamSlug=` 不正値 → 200（B でも `dannyshine` 指定可） | 認可は **taskId 所属** で見ている可能性大（単体では賞金対象外） |
| 2026-12-14 | Cursor MCP `adam` → OAuth 完了（`~/.cursor/mcp.json`） | 初回は dannyshine 想定；itpro 再承認後 `get_context`→**itpro** / itprosomething@ |

---

## 検証済み・棄却（Kill）

| ID | 結論 | 根拠 |
|---|---|---|
| H-01（Web `GET /tasks/{id}`） | **陰性** | 双方向 404。サブリソース `/messages` `/files` 等も 404 |
| H-07（Web `billing/{slug}/overview`） | **陰性（読取経路）** | 他 slug は 404。Enterprise `/v1` は未検証 |
| H-02（MCP `get_file` / `list_files` / `select_workspace`） | **陰性（今回の経路）** | itpro OAuth で `get_context.team=itpro`。dannyshine の teamId / taskId を workspaceId・fileId に指定 → **not_found**（`state/mcp-cross-tenant-itpro-2026-12-14.json`） |
| H-08（Public link） | **陰性（意図動作）** | `shareToken` 22 文字。未認証 `GET /tasks/{uuid}` は **401**。公開読取は `api.adam.new/share/{token}` のみ（自タスクで検証後 **Private に戻した**）。`state/public-share-2026-12-14.json` |

---

## 仮説キュー（未検証）

| ID | 仮説 | 分野 | スキル | 優先 | 状態 |
|---|---|---|---|---|---|
| H-01b | `GET /v1/tasks/{id}`・`GET /v1/files/{id}/content`（**Enterprise API 鍵**）が他 WS ID で 200 | Web2 API | `hunt-idor` | P1 | Personal WS は `enterprise API key required`（401）。Enterprise プラン要確認 |
| H-02 | MCP ツール（`list_devices`, file read 等）が **選択 WS 外** のリソースを返す | MCP | `mcp-server-audit` | P1 | file/workspace 経路は陰性。engineering WS 作成後の BOLA は未検証 |
| H-03 | `tools:execute` スコープなしクライアントが **書込/デバイス/課金ツール** を呼べる | OAuth/MCP | `hunt-oauth`, `mcp-server-audit` | P0 | itpro 接続は **全スコープ承認済み**（`tools:execute` 含む）。**最小スコープ接続**で再試験要 |
| H-04 | Web UI の内部 API（`_serverFn` 等）が **セッションと API の認可不整合** | Web2 SPA | `hunt-spa-api`, `recon-js-bundle` | P1 | 要ログイン + JS 解析 |
| H-05 | アップロードファイルの **直リンク / UUID 列挙** で他ユーザー取得 | Files | `hunt-file-upload`, `hunt-idor` | P1 | 要 2 アカウント |
| H-06 | エージェントタスク内プロンプト注入で **サンドボックス外ファイル読取** | AI/RCE | `agentic-app-audit`, `hunt-rce` | P1 | 自己タスクのみ・低頻度 |
| H-07 | 課金 API/UI で **他 WS の billing summary** | Business | `money-logic` | P2 | Web slug 経路は陰性・v1 残 |
| H-08 | Publish「Public link」トークンが **低エントロピー** または **task UUID のみ** で読取可能 | Share | `hunt-public-share-preview` | P1 | **UUID バイパスなし**・トークン列挙は未実施（低頻度のみ） |
| H-09 | 招待リンク（Copy invite）が **ゲスト権限昇格** または **期限なし再利用** | AuthZ | `hunt-capability-link-authz` | P1 | 自タスク・2 ブラウザプロファイル |

---

## 提出候補

（なし）