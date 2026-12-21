# Adam — Bug Bounty / VDP

| 項目 | 値 |
|---|---|
| 正式名 | Adam (Adam AI Labs, Inc.) — AI mechanical engineer / CAD copilot |
| 種別 | **Self-hosted bug bounty**（報酬表あり） |
| 正本 URL | https://adam.new/bug-bounty |
| IssueHunt | **未確認** — `issuehunt.io/programs/db5804cf-1391-483c-84ac-6d398dbce725` は API 上 **別ドメイン（oripaone.jp）** のプログラム。Adam 用の IssueHunt UUID は要ユーザー確認。 |
| 公式規約の再確認日 | 2026-12-15（JST） |
| エンゲージメント種別 | Bug bounty（影響実証必須。スキャナーのみ・ベストプラクティス単体は不可） |

## 1. In Scope（正本: adam.new/bug-bounty）

- `adam.new` 配下の **Web アプリケーション全体**
- プロダクトが使う **公開 API**
- **認証・セッション・課金（billing）** フロー
- **エージェントのサンドボックス分離** と **ファイルハンドリング**

### 1.1 実装上の主要アセット（ドキュメント・実測）

| アセット | URL / ホスト | 備考 |
|---|---|---|
| Web + MCP（hosted） | `https://adam.new/`、`https://adam.new/mcp` | MCP は OAuth（Bearer）。未認証は 401 |
| サインイン | `https://adam.new/login` | Google / Email / ChatGPT / SSO |
| Workspace API（Enterprise） | `https://api.adam.new/v1/*` | Enterprise API key。OpenAPI: docs Workspace API |
| OAuth / OIDC | issuer `https://api.adam.new/auth` | `.well-known/oauth-authorization-server` は `adam.new` で 200 |
| ドキュメント | `https://docs.adam.new/` | Cloudflare。API 仕様・MCP 接続手順 |
| マーケ / 静的 | `adam.new` 各ページ | `robots.txt` は `/api/`・`/_serverFn/` を Disallow |
| デスクトップ | Adam Desktop / Connector | スコープ上は「adam.new エコシステム」；検証は自分の端末のみ |

**Smart contract / on-chain:** プログラム・製品説明から **対象外**（Web2 + AI agent が主戦場）。

**モバイルネイティブアプリ:** 公開バウンティ本文に明記なし → **モバイル専用はスコープ未確認**（Web は in scope）。

## 2. Out of Scope

- **DoS / ボリュームベース攻撃**
- **ソーシャルエンジニアリング**（チーム・ユーザーへのフィッシング）
- **影響を示せない自動スキャナー結果**
- **エクスプロイトのないベストプラクティス**（ヘッダー、SPF/DMARC 等）
- **連携先サードパーティ**（ベンダーへ報告）

## 3. 報酬・受理影響（正本）

| Severity | Bounty (USD) | 例（正本） |
|---|---|---|
| Critical | $100 | RCE、完全アカウント乗っ取り、**他顧客データへのアクセス** |
| High | $50 | 権限昇格、認証バイパス、重大なデータ露出 |
| Medium | $25 | 限定されたデータ露出、機微操作の CSRF、特殊なユーザー操作が要る問題 |
| Low | $10 | 影響のある軽微な問題 |

重複は **先着**。不確実な場合は事前に `hello@adam.new`。

## 4. ルール・セーフハーバー

- **自分のアカウント・自分のデータのみ**でテスト。他者データに触れたら停止し報告。
- データの持ち出し・サービス妨害・他ユーザーへの劣化禁止。
- 公開前に、修正のための期間として **90 日** を確保する。
- **1 レポート 1 Issue**、再現手順を明確に。

連絡: `hello@adam.new`（バウンティフォームも `adam.new/bug-bounty`）。

## 5. 分野別の攻撃面とスキル対応

| 分野 | Adam での該当箇所 | 主なリスククラス | 既存スキル（`.claude/skills`） |
|---|---|---|---|
| **Web2** | SPA、`/login`、Teams、Files、Projects、Billing UI | IDOR、認可バイパス、CSRF、セッション | `hunt-spa-api`, `hunt-idor`, `hunt-tenant-isolation`, `hunt-session`, `hunt-csrf`, `hunt-business-logic` |
| **Web2 API** | `api.adam.new/v1`（tasks, files, projects, automations, billing, integrations） | BOLA/IDOR、スコープ過剰な API key、Idempotency 悪用 | `hunt-spa-api`, `hunt-idor`, `hunt-auth-bypass`, `hunt-race-condition` |
| **OAuth / MCP** | `https://adam.new/mcp`、OAuth scopes（`tools:execute` 等） | 同意すり抜け、ワークスペース取り違え、過剰スコープ、confused deputy | `hunt-oauth`, `mcp-server-audit`, `hunt-oidc-implementation` |
| **AI / Agent** | タスク実行、ツール実行、承認フロー、プロンプト経由の操作 | 間接プロンプト注入、ツール権限の過剰、サンドボックス脱出 | `agentic-app-audit`, `llm-redteam`, `hunt-llm-ai`, `hunt-codegen-exec` |
| **Sandbox / RCE** | 「isolated sandboxes」、ファイルアップロード、コマンド/デバイスツール | サンドボックス脱出、任意ファイル読取、RCE | `hunt-rce`, `hunt-file-upload`, `hunt-ssrf` |
| **Desktop** | Adam Desktop / CAD コネクタ | ローカル特権、ペアリング不正 | `electron-desktop-security` |
| **課金** | `/v1/billing/summary`、プラン変更 UI | 他 WS の使用量参照、課金操作の認可 | `hunt-business-logic`, `money-logic` |

**Web3 / Smart Contract:** 該当なし（スキル追加不要）。

**新規スキル:** 上記でカバー可能。Adam 専用スキルは未作成（正本が汎用 Web+API+MCP のため）。

## 6. 優先テスト計画（R1–R3・Level 3 志向）

1. **テナント分離（Critical 例）** — ワークスペース A の API key / OAuth セッションで、ワークスペース B の `taskId` / `fileId` / `projectId` を読めないか（`GET .../content` 含む）。
2. **MCP `tools:execute`** — 承認スコープ外の操作、他ワークスペースへのツール呼び出し、レート制限・Idempotency 以外の認可穴。
3. **Web セッション** — ブラウザ Cookie / セッションと API key の同等性、水平・垂直 IDOR（UI と API の不整合）。
4. **ファイル** — アップロード → ダウンロード URL の推測、共有リンク、メタデータ漏えい。
5. **OAuth** — `redirect_uri`、動的クライアント登録、scope ダウングレード/アップグレード、PKCE 必須性（`oauth-authorization-server.json` を参照）。
6. **サンドボックス** — エージェントに与えたファイル/プロンプトのみで、ホスト・他テナント・メタデータサービスへの到達（自己アカウント内・低強度）。

## 7. ベースライン観測（2026-12-14、未ログイン）

| エンドポイント | 未認証結果 |
|---|---|
| `GET api.adam.new/v1/tasks` | 401 `A valid enterprise API key is required` |
| `GET api.adam.new/v1/files/{uuid}` / `.../content` | 401（同上） |
| `POST/GET adam.new/mcp` | 401 `A Bearer credential is required` |
| `GET adam.new/.well-known/oauth-authorization-server` | 200（scopes 一覧公開） |

→ 匿名での明確なデータ読取は **この時点では未確認**。ログイン後・2 ワークスペースまたは 2 アカウントで IDOR 系を優先。

## 8. 提出経路

- フォーム: https://adam.new/bug-bounty 。提出用アカウントは不要。報奨の受領や返信を希望する場合は連絡先メールアドレスを記載する。
- メール: hello@adam.new

## 9. 作業ディレクトリ

| 用途 | パス |
|---|---|
| 本ファイル | `Source/adam/PROGRAM.md` |
| 候補 | `Source/adam/FINDINGS.md` |
| API/OAuth 保存 | `Source/adam/state/` |
| 作業 | `targets/adam/` |

## 10. Cursor MCP 接続（OAuth）

正本: [docs.adam.new/mcp/connect#cursor](https://docs.adam.new/mcp/connect#cursor)

| 項目 | 値 |
|---|---|
| Server URL | `https://adam.new/mcp` |
| 設定ファイル | `~/.cursor/mcp.json`（2026-12-14 反映済み） |
| 認証 | OAuth 2.1 + PKCE（**Cursor が自動クライアント登録**） |
| リソースメタデータ | `https://adam.new/.well-known/oauth-protected-resource/mcp` |

**手順（ユーザー操作）**

1. Cursor を再起動するか **MCP サーバー一覧を再読込**（Settings → MCP）。
2. サーバー **`adam`** を有効化し、**Sign in / Connect**（OAuth）を開始。
3. ブラウザで Adam にログイン → ワークスペース **`dannyshine`** を選択 → 権限を確認して承認。
4. Adam 側 **Settings → Developer → Connected apps** にクライアントが出ることを確認。
5. 接続確認（読取のみ）: ワークスペース名・`list_devices` 等（[Verify the connection](https://docs.adam.new/mcp/connect#verify-the-connection)）。

バウンティ検証用メモ: 最初は **最小スコープ** で接続し、不足時のみ `tasks:read` / `tools:execute` を追加承認。H-03 は **スコープなし接続**と **tools:execute あり**の差分比較が目的。

記録: `Source/adam/state/mcp-cursor-setup-2026-12-14.json`
