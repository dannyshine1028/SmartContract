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
| 2026-12-14 | メイン JS `index-CqXEzwtZ.js` → **703** パス・`api.adam.new` 向け REST テンプレ多数 | `/_serverFn/` は TanStack 系 RPC。`GET /tasks/{id}/messages` は自タスクでも **404**（GET 非対応の可能性） |
| 2026-12-14 | `GET /tasks/count?teamSlug=dannyshine` → **200** `count:3`；`teamSlug=itpro` → **404 Team not found** | 他 WS 集計の単純 IDOR は陰性（H-01 と整合） |

---

## 検証済み・棄却（Kill）

| ID | 結論 | 根拠 |
|---|---|---|
| H-01（Web `GET /tasks/{id}`） | **陰性** | 双方向 404。サブリソース `/messages` `/files` 等も 404 |
| H-07（Web `billing/{slug}/overview`） | **陰性（読取経路）** | 他 slug は 404。Enterprise `/v1` は未検証 |
| H-02（MCP `get_file` / `list_files` / `select_workspace`） | **陰性（今回の経路）** | itpro OAuth で `get_context.team=itpro`。dannyshine teamId を `select_workspace` → **not_found**。`list_workspaces` は **空**（`state/hypothesis-pass-2026-12-14-evening.json`） |
| H-09（招待・協力者 AuthZ） | **陰性（提出候補なし）** | リンクのみ参加は **404**。**Can edit**: `PATCH title` **200**（想定内）；`shareMode` / **DELETE** / 協力者管理 **403**；Share Task UI **disabled**。**Can view**（タスク `87684ab6`）: 招待 **accepted**・`role: viewer`；タスク/ファイル **読取 200**；**メッセージ入力 UI なし**；`PATCH title`・`POST …/messages/continue` は **403**（view-only）；共有設定・削除も **403**。`state/h09-collaborator-matrix-2026-12-15.json`, `state/h09-can-view-invite-2026-12-15.json` |
| H-05（ファイル `…/files/{fileId}/content`） | **陰性（提出候補なし）** | 共有 `d8c69bfb-…`：オーナー/itpro協力者 **200**、未認証 **401**。非共有 `7ed2177e-…`（タスク `87684ab6`・協力者なし）：itpro は **404 File not found**（`dannyshine`/`itpro` slug 両方）。他 WS ファイル一覧 **404**。`state/h05-files-2026-12-15.json`, `state/h05-itpro-reads-2026-12-15.json` |
| H-07（audit-log / billing 読取） | **陰性（Web）** | A セッションから `teams/itpro/audit-log`・`export`・`teams/{B_teamId}/audit-log` → **404 Team not found** |
| H-08（private 時の share API） | **陰性（内容漏えいなし）** | `shareMode=private` でも owner API に `shareToken` は付与。未認証 `GET /share/{token}` / `/meta` は **200・短文（~27B）** でマーカーなし。無効トークンも同サイズ（列挙オラクル程度） |
| H-08（Public link） | **陰性（意図動作）** | `shareToken` 22 文字。未認証 `GET /tasks/{uuid}` は **401**。公開読取は `api.adam.new/share/{token}` のみ（自タスクで検証後 **Private に戻した**）。`state/public-share-2026-12-14.json` |
| H-04（`_serverFn` / SPA vs REST） | **陰性（提出候補なし）** | Share/Billing UI で `GET /_serverFn/{hash}?payload=…` を捕捉。他 WS の `billing/*/overview`・`teams/*/members` は **404**（itpro→dannyshine）。`_serverFn` の slug 差し替えは **500/エラー**。タスクファイル RPC は **協力者/viewer のタスクのみ 200**（H-05/H-09 と整合）。`state/h04-serverfn-capture-2026-12-15.json` |
| A-05（協力者→他 WS Team シークレット） | **陰性（itpro セッション）** | itpro（タスク協力者・**dannyshine 非メンバー**）で `GET teams/dannyshine/{credentials,developer-api-keys,oauth-connections,integrations,automations,developer-access}` → **404 Team not found**。自 `teams/itpro/credentials` **200** 空。`state/a05-b01-a02-matrix-itpro-full-2026-12-15.json` |
| B-01（協力者の招待連鎖） | **陰性** | itpro 非オーナー → **403** owner のみ招待。**dannyshine オーナー** → itpro へ `POST …/collaborators` **201**（想定内）。`state/a05-b01-a02-matrix-dannyshine-2026-12-15.json` |
| A-02（エージェント REST・実行中/pending） | **陰性／実行ブロック** | **ライブ実行不可**: dannyshine/itpro とも **402** `insufficient_credits`（協力者 send-all）；共有タスク `ownerRunState: insufficient_credits`。**アイドル**: stop→**201** `success:true`。**resolve** 古い call→**201** `settled:false`（itpro 協力者・viewer **403** で再確認）。**pending 実証なし**。Trial 不可（itpro `trialEligible:false`）→ 有料化までブロック。`a02-running-pending-2026-12-15.json` / `a02-itpro-agent-probe-2026-12-15.json` |
| H-10（HTML injection・title） | **陰性（提出候補なし）** | owner/collaborator とも `PATCH title` 200・API **生保存**。**UI**（サイドバー・タスク行・`aria-label`）は **エスケープ表示**（`rawB`/`rawImg` なし）。`document.title` は img ペイロード時 **生文字列**（タブ表示のみ）。viewer は title PATCH **403**。チャット `continue` HTML → **201 continued:false**。`state/h10-html-injection-dannyshine-2026-12-15.json` / `h10-html-injection-itpro-2026-12-15.json` |

---

## 仮説キュー（未検証）

| ID | 仮説 | 分野 | スキル | 優先 | 状態 |
|---|---|---|---|---|---|
| H-01b | `GET /v1/tasks/{id}`・`GET /v1/files/{id}/content`（**Enterprise API 鍵**）が他 WS ID で 200 | Web2 API | `hunt-idor` | P1 | Personal WS は `enterprise API key required`（401）。Enterprise プラン要確認 |
| H-02 | MCP ツール（`list_devices`, file read 等）が **選択 WS 外** のリソースを返す | MCP | `mcp-server-audit` | P1 | file/workspace 経路は陰性。engineering WS 作成後の BOLA は未検証 |
| H-03 | `tools:execute` スコープなしクライアントが **書込/デバイス/課金ツール** を呼べる | OAuth/MCP | `hunt-oauth`, `mcp-server-audit` | P0 | **2026-12-15 itpro**: DCR `https://example.com/callback` **201**（登録レコードは全スコープ文字列）。**同意 UI** は `tasks:read` のみ明示。トークン `scope_granted: tasks:read` → **PATCH title / billing → 401**（昇格なし）。Cursor MCP は引き続き一括同意。Trial **不可** → `run_command`/`create_workspace` の scope vs paid 分離は未。**提出候補なし**。`h03-oauth-mcp-2026-12-15.json` / `h03-oauth-trial-itpro-2026-12-15.json` |
| H-04 | Web UI の内部 API（`_serverFn` 等）が **セッションと API の認可不整合** | Web2 SPA | `hunt-spa-api`, `recon-js-bundle` | P1 | **完了・陰性**（2026-12-15）。`state/h04-serverfn-capture-2026-12-15.json` |
| H-05 | アップロードファイルの **直リンク / UUID 列挙** で他ユーザー取得 | Files | `hunt-file-upload`, `hunt-idor` | P1 | **完了・陰性**（2026-12-15）。協力者以外の `fileId` 直読は **404** |
| H-06 | エージェントタスク内プロンプト注入で **サンドボックス外ファイル読取** | AI/RCE | `agentic-app-audit`, `hunt-rce` | P1 | 未実施（エージェント実行・コストあり） |
| H-07 | 課金 API/UI で **他 WS の billing summary** | Business | `money-logic` | P2 | Web/MCP 自 team のみ。Enterprise `/v1` は鍵なし 401 |
| H-08 | Publish「Public link」トークンが **低エントロピー** または **task UUID のみ** で読取可能 | Share | `hunt-public-share-preview` | P1 | Public 時は前回検証済。**Private 時は share API が空応答**（列挙は実施せず） |
| H-09 | 招待リンクが **ゲスト権限昇格** または **期限なし再利用** | AuthZ | `hunt-capability-link-authz` | P1 | **完了・陰性**（2026-12-15）。Can view 書込も **403** |

---

## 提出候補

（なし）