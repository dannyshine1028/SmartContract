# PROGRAM — ActiveInbox Bug Bounty Programme

- Program: ActiveInbox Bug Bounty Programme（メール報告型 VDP、報酬あり）
- URL: https://activeinboxhq.com/bugbounty （2026-12-15 取得）
- 報告先: **support@activeinboxhq.com** （ページ上の Cloudflare email-protection を復号して確定）
- 提出方法: 報告書を `support@activeinboxhq.com` へメールで送付
- 回答経路: 同一メール（プラットフォームやバウンティダッシュボードは無し）
- 回答速度: 「we'll reply as quickly as possible」。SLA の数値指定は無し

除外（Exclusions）が優先される。

## 1. Reward table（2026-12-15 ページ表示）

| Severity | Reward |
|---|---|
| Major | $1k |
| Significant | $400 |
| Minor | $100 |
| Negligible | $10 |

- 金額のみで-CVSS 換算なし。**impact-based**：「In doubt, we base all payouts on impact (what can actually be done with the vulnerability and what is the consequence to the user, or ActiveInbox as a viable service provider)」。
- 重大度の一次基準は **Privacy Data Record によるデータ分類**（下記 §3）。例示表:
  - Shell access to server systems → **Major**
  - SQL Injection → Minimal（Data Record 該当データに影響する場合は当該指定が優先）
  - Working XSS/CSRF/SSRF → Minimal（複数ユーザーに影響する場合）／Negligible（単一ユーザーのみ）。Data Record 該当データに影響する場合は当該指定が優先。
- 回答 SLA の明記なし。24h/72h 等の記述は無い（「we'll reply as quickly as possible」）。

## 2. Restrictions（厳格に順守）

- **No automatic scanning**
- **No DoS**
- ローカルインストール型マルウェアによる攻撃は、**配布経路が成立すること**が条件（AV/マルウェア対策で防がれないこと）。
  → ただし新 `Claude.md` §0.1 は「モバイルアプリ本体は現方針では除外」とし、本案件はブラウザ拡張なので対象。静的解析・非破壊的手動検証を優先。

## 3. Targets とデータ記録（重大度の物差し）

公開して到達できるターゲットは次のとおり:

| Surface | Reachability (2026-12-15) | Role |
|---|---|---|
| `www.activeinboxhq.com` | 公開（Cloudflare → Heroku） | サイト本体（レガシー `account/*_ws.php` は全 404 = 廃止済み） |
| `accounts.activeinboxhq.com` | 公開（Cloudflare） | アカウント認証（`/login`, `/socialite/googleid`）、`/1.0/*` 管理API クライアント |
| `api2.activeinboxhq.com` | **公開**（Heroku `globular-mosquito-…herokudns.com`） | 実 API（Laravel。`/1.0/login/*`, `/1.0/subscriptions/*`。偽 Authorization は 401） |
| `api3.activeinboxhq.com` | **公開**（Heroku `stark-rooster-…`。2026-12-15 動的確認） | 実 API（v7 拡張機能の既定ルート。api2 と同種の 401/404/405 挙動） |
| `userstate.activeinboxhq.com` | **公開**（Heroku `basic-sands-…`。Express/Node。2026-12-15 動的確認） | 未認証では `Cannot GET /`（404）のみ。エンドポイントは要アカウント |
| `blog.activeinboxhq.com` | 対象外（Wordpress.com ホスティング） | 除外 |
| `stats2.activeinboxhq.com` | 公開だが **503**（ALB バックエンド不通） | 統計 |
| `api.activeinboxhq.com` / `app.activeinboxhq.com` / `api-staging.` / `app-staging.` | **DNS NXDOMAIN**（8.8.8.8 / 1.1.1.1 双方で確認） | 社内/VPN限定または廃止。公開到達不可 → 攻撃対象外。staging も公開不可。 |
| Chrome 拡張機能（現行） | Web Store `oeehiifcaeengdofhogmkblhkmpephcj` / **v7.12.06 MV3**（`recon/chrome.crx`） | メインの攻撃面（PKCE + `IBF:temporarytokenized`） |
| Firefox 拡張機能（AMO 現行） | AMO addon 3209 / **v6.0.47resigned1 MV2**（`recon/addon-3209.xpi`） | 旧世代（MD5 認証・v6 API 参照だが API は NXDOMAIN） |
| モバイルアプリ | 別途注意（下記 §5） | サーバ側に OAuth トークン保管あり |

Precise Data Record（https://www.activeinboxhq.com/privacy#data_class、**2021-01-22 時点**）:

| Data | Storage | Breach Risk Severity |
|---|---|---|
| **OAuth Tokens** | ローカル機械（拡張機能） | **Major**（Gmail データへの鍵丸ごと。Google の異常検知で悪用は制限される） |
| **Email cache** | ローカル機械（拡張機能） | **Significant**（特別category データを含む可能性） |
| **Email Notes & Sub Tasks** | **サーバ** | **Significant**（freeform。相手の立場で都合の悪い意見などを含む） |
| Partial Address / IP / カード下4桁 | サーバ | Minor |
| メール/名前、Email/Name | サーバ | Minor |
| Year of birth, High level location, Referrals, Survey, Job title | サーバ | Minor |
| Product Preferences, registered interest, Web/App interaction | サーバ | Negligible |
| Email reads（既読通知） | サーバ | Negligible |

**重大度設計上の要点**: サーバーの Email Notes/Sub Tasks とローカル Email cache は Significant（$400）。サーバー側は Email ID のみを保持し、メール本文は持たない（Email cache はローカル）。

## 4. 拡張機能（主な攻撃面）

**2026-12-15 更新**: Chrome 現行版（v7.12.06, MV3, `recon/chrome.crx` 取得済み・展開 `recon/crx/`）と Firefox AMO 現行（v6.0.47resigned1, MV2）では**世代が異なる**。以下の v6 記述は Firefox 版の静的解析結果。v7 の現行認証モデルは §4.1。

### 4.1 現行 Chrome 版 v7.12.06（MV3）の認証モデル（静的解析で確定）

- `permissions`: `storage`, `identity`, `scripting` + `host_permissions`: `https://mail.google.com/`, `https://*.googleapis.com/`, `https://*.activeinboxhq.com/`
- CSP 厳格（`default-src 'none'`）、`web_accessible_resources` **1 件**のみ、`http://` 平文参照 **0 件**
- 認証フロー（PKCE）:
  1. `GET {apiRoot}/anon/auth-code-for-client-id-token/{redirect_b64}/{S256}/{code_challenge}` → `chrome.identity.launchWebAuthFlow`（loopback リダイレクトで `?code=` 取得）
  2. `POST /1.0/login/client-id-token-with-auth-code`（認証不要）に `{email, id_token, id_token_for_client_shortcode: "activeinbox restricted SINGLE_EXTENSION_USE_ONLY", auth_code, code_verifier, client: "browser_extension"}` → 応答 `{token, device_session}`
  3. 以後の API 呼出し: `Authorization: IBF:temporarytokenized token="<email>",temporarytoken="<token>",client="browser_extension"`（一時トークンはメモリ内キャッシュのみ。401 で再認証）
- trial 作成: `POST /1.0/login/create-trial-id-token`（認証不要ルート。**Google id_token 必須**）
- API ルート決定: `getActiveInboxApiRoot` が `current=="3"` なら `https://api3.activeinboxhq.com/1.0`、既定は api2
- 旧 `IBF:simple`（MD5 password）/ `CONSUMER_SECRET` は**v7 バンドルに存在しない**（廃止済み）
- 動的検証（2026-12-15）: 偽 `IBF:simple` / 偽 `google_jwt` は api2/api3 とも一貫して 401 → サーバ側検証は有効

### 4.2 Firefox 版 v6.0.47resigned1（MV2・旧世代）

- 取得済み: `targets/activeinboxhq/recon/addon-3209.xpi`（1.67MB）。展開先 `targets/activeinboxhq/recon/xpi/`。
- Chrome 直接 CRX（`www.activeinboxhq.com/ActiveInbox.6.0.39.crx`）は **404**。配布は Chrome Web Store 経由のみ。
- manifest_version **2**、`permissions`: `https://mail.google.com/`, `https://*.activeinboxhq.com/`, `storage`, `identity`
- `oauth2.client_id`: `40924712593-p5ot5nveks2fgdfhgvg9bhlaqq1t9ut7.apps.googleusercontent.com`、**scopes = `email`, `profile` のみ**（Gmail 読み取りスコープなし）
- `content_scripts`: `activeinbox.js` を `mail.google.com/*` に `all_frames: true` で注入
- `web_accessible_resources` に内部ファイル（`background.js`, `oohelper.js`, `giLogger.js` など）を含む（293 件。実ファイル欠落 0・秘密情報なしは動的検証済み。v7 では 1 件に縮小）
- `key`（拡張 ID）公開。MV2。

### 認証モデル（静的解析で確定）

旧レガシー面（`www.activeinboxhq.com/account/*_ws.php`）:

| Endpoint | Method | 認証情報 |
|---|---|---|
| `login_ws.php` | **GET** | `email`, `passwordHash`, `systemid`, `lang`, `utc_offset_seconds`, `disabled`, `oauth_token` |
| `create_trial_ws.php` | **GET** | `email`, **`password`（平文）**, `confirmPassword`, `firstname`, `lastname` |
| `write_note_ws.php` | **GET** | `email`, `passwordHash`, `data_version=2`, `json`（ノート内容） |
| `need_help_ws.php` | GET | `email`, `passwordHash`, `action` |
| `set_experiment_ws.php` | GET | `email`, `passwordHash`, `name`, `variant` |
| `reset_password.php` | GET(page) | `email`, `eh=md5(email)` |

- **`passwordHash = MD5(password)`**（塩なし、`gihex_md5`）。→ パスワードハッシュ自体が bearer credential。
- **`passwordHash` は GET クエリ文字列で送信**される → プロキシ/サーバログ/Referer に資格情報が残留。
- **`create_trial_ws.php` は平文パスワードを GET で送信**。

新 API 面（`gtdApiClient`, `/1.0/` 39ルート）:

- 環境: `live=https://api.activeinboxhq.com`（**NXDOMAIN**）, `staging=https://api-staging...`（**NXDOMAIN**）, `mark=http://api.activeinbox.site`（**NXDOMAIN**）
- 認証ヘッダ形式: `IBF:simple token="<email>", secret="<md5(password)>", consumer_key="98syfawj0fafjdf6644ra7w8as0f"`（`AUTH_TYPE_TOKENIZED` は同形式の tokenized 版）
- **`CONSUMER_SECRET = j93jfgkefegeargaa3f3fgaga9ajisdf` が拡張機能 JS に平文で埋め込み**（`CONSUMER_KEY` も同様）。署名（standard/hmac）実装は `_generateStandardAuthHeader:function(){}` と**空**。→ simple モードでは secret はハッシュ値 liga在、consumer_secret は未使用。サーバ側で consumer_secret による制限 quarentenaかを確認する必要あり。
- OAUTH 必須ルート: `dinr_enable`, `get_folder_data`, `set_folder_data`, `set_webhook`
- OAUTH2 必須ルート: `set_send_later`, `set_auto_reply`
- `get_login_temp_code` → `/1.0/login/temp-code`（`login_tmp_code` を URL に埋め込んでアカウント遷移）

主要ルート（39件、うち注視対象）:
`GET/POST/PUT/DELETE /1.0/threads|thread-meta|folders|deadlines|webhooks|network-threads|send-later|auto-contact|account/prefs|referrals|login/temp-code|read-receipt-tracking|help-data`

## 5. モバイルアプリに関する注意（スコープ判断）

`/security` に明記: "**our mobile app still needs to be updated**"、モバイルアプリでは **OAuth トークンがサーバ保管**（ブラウザ拡張はローカル保管）。同ページは「組織のセキュリティ要件に応じてモバイルアプリを使用しないほうがよい」推奨と明記。
→ モバイルアプリ単体の評価・報告は Targets（拡張機能中心）と整合するかが未確定。**着手前に support へ確認**。

## 6. Exclusions（対象外）

- HTTP 404、および既知の公開ファイル/ディレクトリの開示（例 `robots.txt`）
- **Clickjacking**（および clickjacking 経由でしか成立しない問題）
- 匿名ユーザー*H形态への CSRF（例: ログインフォーム、問い合わせフォーム）、およびログアウト
- 非機密データを含むエラーメッセージ
- `blog.activeinboxhq.com`（Wordpress.com ホスティング）

## 7. Report Criteria（受理要件）

1. Business Impact — ActiveInbox への影響
2. Steps to reproduce
3. Visual evidence（スクリーンショット、添付ファイル）
4. Likelihood of Discovery および subsequent Exploitation

→ 本ワークスペースの `Report.md`（HackenProof 8-section 形式・Immunefi 形式）は本プログラムに**そのまま適用できない**。§3 手順（Impact-first / 証拠ファイル / 適格性判断）は汎用なので流用だが、提出フォーマットは上記4項目に合わせる必要あり。

## 8. Header 観察（2026-12-15）

- ルート（静的配信）: `access-control-allow-origin: *` + `access-control-allow-credentials: true` を**同時送出**（→ RFC: ブラウザが credentials 付き cross-origin read を遮断。実用上の CORS 悪用にはならないが、仕様の不整合）。`/account/*_ws.php` 等 API パスには付与されない。
- `x-frame-options: SAMEORIGIN`、`x-content-type-options: nosniff`、`strict-transport-security: max-age=1`（**max-age=1 は無効同義**）、`server: cloudflare`
- `security.txt`（`/.well-known/security.txt`）は不在 → `/security` と `/bugbounty` が正規の案内先。

## 9. 制約と残作業

- 自動スキャナ禁止 → 本案件の `program.yaml` は `allow_active_scan: false`。
- テストアカウント: `accounts.activeinboxhq.com/login` は **Google ログイン必須**（`/socialite/googleid`、TOTP 有）。trial 作成は v7 拡張機能内のフロー（`POST /1.0/login/create-trial-id-token`、Google id_token 必須）。**§6 により TOTP 入力等の認証操作は人が実施**。
- 人間への確認事項（2026-12-15 時点）:
  1. **拡張機能のコードレビューは対象か** — Targets 節が「most data within the browser extension」と拡張機能を明示言及 → 対象として妥当。ただし現行 Chrome v7 は設計が健全（PKCE・厳格 CSP・WAR 1 件・平文参照 0）で、提出候補は発生していない。Firefox AMO 現行が旧世代（v6, MV2）のまま出荷されている点は製品品質問題でセキュリティ脆弱性とは言い難い。
  2. ~~`api.`/`app.`/`*-staging.` の DNS~~ — NXDOMAIN 確認済み、報告対象なし。
  3. モバイルアプリは §0.1 で対象外（確認済み）。
  4. ~~`CONSUMER_SECRET` 平文埋め込み~~ — 動的検証で影響仮説が否定済み（サーバ側 401 検証有効・v7 で廃止）。
- **残検証**（TOTP 入力後）: `user-admin/*` の一般ユーザーアクセス（縦権限昇格）、`login/temp-code` の単一用途性、拡張 API の横方向認可、`userstate` の実エンドポイント。→ FINDINGS.md「残検証」参照。

## 10. 参照（取得日 2026-12-15）

- https://activeinboxhq.com/bugbounty （規約・報酬・除外・報告基準）
- https://www.activeinboxhq.com/privacy#data_class （Precise Data Record・重大度基準）
- https://www.activeinboxhq.com/security#network_diagram （脅威モデル、モバイルアプリの注意）
- https://accounts.activeinboxhq.com/login （認証導線）
- https://addons.mozilla.org/firefox/downloads/latest/3209/ → `activeinbox_gmail_gtd-6.0.47resigned1.xpi`
