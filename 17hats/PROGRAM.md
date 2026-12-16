# 17hats — PROGRAM.md

最終更新: 2026-12-14 (Asia/Taipei)

## 案件

| 項目 | 内容 |
|---|---|
| 正式名 | 17hats |
| プラットフォーム | **自社 VDP（メール提出）** |
| 種別 | VDP（無償〜少額報酬） |
| 選定理由 | Web/API の実運用 SaaS。連絡先・請求・契約・クライアントポータルという機微データを扱い、認証/認可とテナント分離の検証余地がある |
| 提出先 | `security@17hats.com` |

## 公式根拠（確認済み）

| 項目 | 内容 | 出典 / 確認 |
|---|---|---|
| セキュリティページ | 「Found a vulnerability? Let us know!」 | https://17hats.com/security （2026-12-14 取得、`recon/security.html`） |
| 提出方法 | **メール**: `security@17hats.com` にメールで報告 | 同上 |
| 報酬 | 「If we determine it is an actual vulnerability that requires fixing, depending on its severity, we will reward between **$50 and $500** based on our discretion.」 | 同上（原文） |
| 応答 SLA | 「Please allow up to **21 business days** for response.」 | 同上（原文） |
| 開示 | 明示的な開示ポリシーの記載なし。既定は非公開（Responsible Disclosure）で扱う | 同上。追加確認は未実施 |
| スコープ | ページに資産リスト・除外リストの明示なし。`17hats.com` とそのサブドメイン（`*.17hats.com`）を対象と解釈し、資産ごとに確認状況を記録する | `security.txt` は 404。`/security` に記載なし＝**スコープ未確認（明示なし）** |
| Known issues / 開示済み | 公式ページに記載なし。HackerOne/Bugcrowd 等のプログラム無し（メール運用） | 未確認（公開資料で確認できず） |

> スコープ状態: **一部確定**（提出経路・報酬・SLA は確定。資産リスト/除外/最低重大度は公式に明示が無いため、常識的な Web/API 範囲で判断し、除外扱いになりやすい所見（ヘッダ欠如・レート制限単体・列挙単体・TLS）は単独提出しない）。

## 対象アセット（実測）

ホスト名の解決結果（2026-12-14）: `app` / `api` / `account` / `portal` / `admin` / `docs` / `ci` / `chat` / `wildcard` / `pages` / `links` は**同一 ALB（44.213.214.168 / 54.173.26.77 / 44.217.123.194 / 100.29.210.123）上の同一 Perl アプリ**。`admin.17hats.com` がログイン画面（`<title>17hats app</title>`）。

| 資産 | 実体 | 状態 |
|---|---|---|
| `admin.17hats.com` (= app/api/account/portal/docs/ci/chat/pages/links) | Perl + Knockout SPA。API は `/perl/<model>/<id>/<action>` | 調査済（未認証） |
| `*.17hats.com`（顧客サブドメイン、8,683 件） | 同一アプリ。Host / `X-Forwarded-Host` でテナント解決。`/portal/` がクライアントポータル | 調査中 |
| `team.17hats.com` | Next.js「Beta Portal — 17hats」（17hats team accounts） | 未調査 |
| `support-ai.17hats.com` | FastAPI（`/health` = `{"status":"ok"}`、docs 無効） | 未調査 |
| `marketplace.17hats.com` | テンプレートマーケット（SPA + `/perl/marketplace` 公開 API） | 一部調査 |
| `www.17hats.com` / `blog.17hats.com` / `help.17hats.com` / `upgrade` / `photographers` / `referrals` | Webflow / WordPress / Intercom | 優先度低 |
| `sale.17hats.com` | Webflow（セール告知） | 優先度低 |

## 許可条件・運用

- 認証が必要な領域はテストアカウント（所有）で検証する。実ユーザーのデータは読まない。
- 破壊的操作（削除・課金）は自分のリソースのみ。課金フローは**実際に請求しない**範囲で検証。
- レート制限に配慮し、同一エンドポイントへの連打は最小限。**ログイン試行は IP 単位で 7 回前後で 429**（実測）。
- PoC は curl とスクリーンショット。トークン・メールは伏せる。

## アプリの基本ワークフロー（把握済み）

1. **事業者（アカウント）**: サブドメイン `<business>.17hats.com` を持つ。ログインは `admin.17hats.com/app/login`。
2. **Contacts**（見込み客・顧客）を登録 → **Projects/Jobs** を作成。
3. **Documents**: Quote（見積）→ Contract（契約）→ Invoice（請求）→ Questionnaire（質問票）。テンプレートは Account Settings > Documents and Templates。
4. **Events / Calendar**、**Tasks**、**Email/SMS**、**Pipelines**、**Workflows**（自動化）、**Products/Services**、**Expenses**、**Time tracking**。
5. **決済**: Stripe / Square / PayPal / Authorize.Net / 17hats Payments（`/perl/account/<gw>/merchant_account`）。
6. **クライアントポータル**: 連絡先ごとに `https://<business>.17hats.com/portal/#/<public_id>/projects|documents|events|account`。ログインは **email + PIN（"Password Protection"、4 文字以上、事業者が設定 / 未設定なら自動生成）**。API は `/perl/contact-portal/<public_id>/...`、ログインは `POST /perl/contact-portal/<public_id>/login?format=json`。
7. **予約ページ**: `/appointment/<public_id>`（クライアント向け公開ページ）。
8. **マーケットプレイス**: 共有テンプレートの売買（`/perl/marketplace`、seller、Stripe）。
9. **OAuth プロバイダ**: `/app/oauth/authorize`, `/oauth/decision`, `/perl/oauth/connections`（Zapier 等の連携）。
10. **スタッフ/管理**: `/perl/super/session/0/switch_user`（アカウント切替）、`/perl/super/account-switcher`、admin toolbar。

### 認証まわりの実測仕様

- セッション: `plack_session`（HttpOnly, Secure, SameSite=Lax）。
- 独自 CSRF ヘッダ: **`X-17hats-CSRF-Prevention: 481`**（JS にハードコードされた定数）。JSON API はこのヘッダ前提。CORS ヘッダは返さず、`OPTIONS` は 404。
- 2FA: TOTP + リカバリコード（`/perl/auth/0/two_factor_*`）。
- 未認証 API は一貫して `401 {"error":"401","message":"Unauthorized"}`。存在しないモデルは SPA の 404 HTML。

## 提出条件（暫定）

- 受理対象: 認証/認可（他者データ・他テナント）、業務ロジック（課金・請求・プラン）、クライアントポータルのアクセス制御、機微情報の露出。
- 除外扱いしやすいもの（単独提出しない）: セキュリティヘッダ欠如、TLS 設定、レート制限の有無のみ、列挙のみ、self-XSS、CORS 無効そのもの。
- CVSS 3.1 を併記。重大度は証拠の範囲で（過大主張しない）。

## 進捗

- [x] スコープ/提出条件の取得（`recon/security.html`）
- [x] サブドメイン列挙（8,683 件、`recon/subs.txt`）、主要ホストの fingerprint（`recon/live_infra.txt`）
- [x] アプリ構造・API ディスパッチャ・認証仕様の把握（`recon/js/` のバンドル解析）
- [x] 未認証 API の権限一覧（全モデル 401、例外は marketplace / contact-portal / signup / auth）
- [ ] **テストアカウントの確保（ブロッカー: 後述）**
- [ ] クライアントポータル（PIN / public_id）の認可検証
- [ ] OAuth プロバイダの redirect_uri / state 検証
- [ ] team.17hats.com / support-ai.17hats.com の調査

### テストアカウントの状況（重要）

`POST https://admin.17hats.com/perl/signup/new`（Webフォームの遷移先）は、**どのメールアドレスでも `400 {"error":{"email":"This login is taken"}}`** を返す（`example.com`・使い捨てランダム・`support@17hats.com` すべて同一）。`tier` / `recaptcha_response`（v3 をブラウザで取得） / `code`（実在の紹介コード） / `timezone` を正しく付けても変化なし。
一方、**`token`（Stripe トークン）を付けると検証を通過**し、`400 {"error":"Unhandled exception for request id …"}`（Stripe への課金段階）まで進む。→ 無料トライアル導線は現在 **有料（カード必須）導線のみ機能**している疑い。カードを持たないため**アカウント作成に未到達**。

- 参考: `/perl/signup/0/sale_quote` は公開（yearly $300 / biyearly $500 / lifetime $1700 + 州税）。
- 参考: `/perl/signup/new/bogo` が有料作成エンドポイント（`expected_total`, `billing_address`, `token`, `recaptcha_response` 必須）。
