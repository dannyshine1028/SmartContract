# 17hats — FINDINGS.md

更新: 2026-12-14 (Asia/Taipei) / 未認証ベースライン中心。状態語彙は Claude.md 第7章（仮説 / 実証済み / 提出候補 / 保留 / 見送り）。
Level は Review-Playbook の証拠段階、R1〜R3 は到達可能性ラダー。

---

## F1. クライアントポータルのログイン API が「顧客か否か」のオラクルになっている（メール列挙）

- **影響仮説（1文）**: 任意の第三者が、ある事業者（`<business>.17hats.com`）の顧客リストに特定メールアドレスが含まれるかを、認証なしで判別できる（取引関係＝機微な個人情報の推測）。
- **期待される動作**: 顧客でないメールと顧客のメールで、外部から区別できる応答差を出さない（または汎用メッセージ）。
- **観測（2026-12-14, curl, UA=Mozilla/5.0）**

| 入力 | 応答 |
|---|---|
| 顧客でないメール | `404`（本文なし） |
| 顧客だが PIN 未設定 | `403 {"error":"You do not have permission to access this resource. not pin protected"}` |

  再現:
  ```
  POST https://<business>.17hats.com/perl/contact-portal/0/login?format=json
  Content-Type: application/json
  X-17hats-CSRF-Prevention: 481
  {"email":"leise@leisejones.com"}   -> 403 not pin protected
  {"email":"nobody@example.com"}     -> 404
  ```
  実測例: `leisejonesphoto.17hats.com` は `info@leisejones.com` と `leise@leisejones.com` の 2 件が 403（＝両方とも顧客として存在）。120 サブドメインのサンプルで 34 件が 403、残りは 404。
  - 大文字小文字は無視（`LOVE@…` も一致）、前後空白は一致しない（`" love@…"` は 404）。
- **追加観測**: 内部フラグ文言 `not pin protected` が外部に露出（`pin_protected` の実装詳細）。
- **Level**: 3（不変条件＝「顧客の有無は外部から分からない」が破れている） / **R1** 不要（未認証） / **R2** 本番 / **R3** 被害者はメールアドレスの持ち主（第三者）
- **重大度の見立て**: Low（CVSS 3.1 AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N = 5.3）。単独では Informative 寄り。**F2 と併記して「ポータル認証の弱さ」としてまとめるのが妥当**。
- **状態**: 実証済み（提出は F2 と合本を検討）

---

## F2. クライアントポータルのログインに試行制限がなく、PIN（4 文字以上）を総当たりできる

- **影響仮説**: 顧客のメールアドレスを知る第三者が、ポータルの PIN を無制限に試行でき、正解すると顧客の契約書・請求書・質問票・イベント情報を閲覧できる（なりすまし）。
- **期待される動作**: アプリ本体のログインは IP 単位で 7 回前後で `429` を返す（実測）。ポータルログインにも同等の制限があるべき。
- **観測**:
  - アプリログイン `POST /perl/auth/login`: 8 回目で `429 {"error":429,"message":"Too many attempts. Wait a little."}`（以降、別メールでも 429）
  - ポータルログイン `POST /perl/contact-portal/0/login?format=json`: **連続 15 回（+15 回）すべて応答、429 なし**
  - PIN 仕様（バンドル解析, `client-portal-project-settings` コンポーネント）: 事業者が「Password Protection」を ON にすると 4 文字以上を設定。未入力なら 17hats が自動生成（`Pin must be at least 4 characters` のクライアント検証、サーバ側でも `pin_protected && pin.length < 4` を検証）
- **未確認（保留理由）**: 実測サンプルに **PIN 保護済みの顧客**が 1 件も見つからず（120 サブドメイン中、顧客として存在した 34 件はすべて「not pin protected」）、**誤 PIN 時の応答と試行制限の実測**ができていない。4 桁 PIN の桁数制約も「4 文字以上」であり桁数を確定できていない。
- **Level**: 2（異常＝無制限） / **R1** 未認証で試行可 / **R2** 本番 / **R3** 顧客データ（要 PIN 保護顧客の存在）
- **重大度の見立て**: Medium（条件付き。PIN 保護顧客が一定数存在することが前提）
- **状態**: **保留**（再開条件: PIN 保護済み顧客を 1 件見つけ、誤 PIN 応答とスロットリング有無を実測する）

---

## F3. 無料トライアル登録が全滅する（`This login is taken` の誤応答）

- **観測**: `POST https://admin.17hats.com/perl/signup/new`（`www.17hats.com/sign-up` のフォーム action）に、未登録のメールアドレスを渡しても常に
  `400 {"error":{"email":"This login is taken"}}`。
  - 検証済みの入力: ランダム `@gmail.com` / `@example.com` / `@outlook.com` / `@aol.com` / 使い捨てドメイン、大文字、`+`、長い local part、実在の紹介コード（`rbhsxxdzfx`, `xcptffwwbz`）、`tier`=plan25/level1..3/freecrm/free 等、`timezone`、reCAPTCHA v3 トークンを**ブラウザ実行で取得して付与**（`grecaptcha.execute(RECAPTCHA_KEY,{action:'submit'})`）→ すべて同一応答。
  - 欠落時は正しく個別エラー: `{"error":{"email":"required"}}` / `Must be a valid e-mail address` / `{"error":{"password":"Password must be at least 8 characters."}}`
  - **`token`（Stripe トークン）を 1 つ付けると検証を通過**し、`400 {"error":"Unhandled exception for request id …"}`（課金段階）へ進む。
- **解釈**: メール重複判定そのものではなく「無料トライアル経路が実質閉じている」状態。Web フォームはエラー時に `e.responseJSON?.error?.password` しか表示しないため、利用者には「Oops! Something went wrong. Try again.」としか見えない。
- **Level**: 3（不変条件＝未登録メールは登録できる、が破れている） / R1 未認証 / R2 本番 / R3 新規利用者
- **重大度**: 機能障害。セキュリティ脆弱性としては **Low〜Info**（ただし調査上の重大な制約）
- **状態**: 実証済み / **提出は保留**（セキュリティ影響が弱い。報告するなら F6 と合わせて「登録・課金導線の不整合」として 1 本）

---

## F4. `/perl/contact-portal/0` が事業者の所有者情報を公開（email / name / phone / timezone / account id）

- **観測**: 任意の顧客サブドメインで `GET https://<business>.17hats.com/perl/contact-portal/0`（未認証）→
  ```json
  {"account":{"id":117328,"name":"Studio Sura LLC",
   "owner":{"email":"info@studiosura.com","name":"Jennifer James-Long",
            "phone":"5412500082","timezone":"America/Los_Angeles"},
   "website":"http://www.headshotseugene.com", ...},
   "portal_settings":{...}}
  ```
- **評価**: ポータルのブランディング表示に必要な範囲（事業者の公開連絡先）。電話番号・タイムゾーンまで返す点はやや過剰だが、公開情報の範囲。
- **Level**: 2 / **重大度**: Info
- **状態**: 見送り候補（F2 の前提情報として利用）

---

## F5. ログイン試行制限が IP 単位・全アカウント共通で、共有 IP では第三者に締め出される

- **観測**: 同一 IP から 7 回失敗すると、以降は**別のメールアドレスでも** `429 Too many attempts`。応答はアカウントの存在と無関係（`ghost-1@example.com` で 8 回目に 429、直後の `info@studiosura.com` も 429）。
- **影響**: オフィス NAT / モバイルキャリア NAT 配下では、1 人の失敗で同一 IP の全利用者がログイン不能になる（軽微な DoS）。逆に攻撃者は IP を変えれば試行を継続できる。
- **Level**: 2 / **重大度**: Low
- **状態**: 保留（レート制限単体は VDP で Informative になりやすい）

---

## F6. 未処理例外の露出（`Unhandled exception for request id …`）

- **観測**: 以下で 400 + 内部例外メッセージ。
  - `GET /perl/accounts`（未認証。他のモデルは 401 を返す）
  - `POST /perl/signup/new/bogo`（Stripe トークン不正時など）
- **評価**: リクエスト ID のみでスタックトレースは出ない。情報量は少ない。
- **Level**: 2 / **重大度**: Info
- **状態**: 見送り

---

## F7. CORS の許可オリジンが固定 `https://www.17hats.com`（credentials 許可）

- **観測**: 任意の Origin（`https://evil.example`, `null`）で `Access-Control-Allow-Credentials: true` + `Access-Control-Allow-Origin: https://www.17hats.com`。テナントサブドメイン上では、そのサブドメイン自身を Origin に指定した場合のみ自身を返す。
- **評価**: 反射はしない（固定 allowlist）。`www.17hats.com` は Webflow でユーザー生成コンテンツが無いため、現状の実害は確認できない。
- **Level**: 1–2 / **重大度**: Info
- **状態**: 保留（`*.17hats.com` のどこかにユーザーコンテンツを置ける場所が見つかれば再評価）

---

## 追加の確認済み事実（未認証 API の権限一覧）

- 認証必須モデル（`GET /perl/<model>/1` → 401）: account, apikey, calendar(s), contact(s), contract(s), document-customizations, email, invoice(s), job(s), marketplace_resources, marketplace_seller, notification(s), pipelines, plans, product(s), questionnaire(s), quote(s), reminder-schedules, resources, scheduling, shared-templates, subscription, tags, task, training-gate, user(s), weather, workflow(s)
- 公開: `/perl/marketplace`（一覧）, `/perl/contact-portal/<pid>*`, `/perl/signup`, `/perl/signup/0/sale_quote`, `/perl/reseller/<n>/config`, `/perl/client/account/<id>/brand_customization`
- 全 HTTP メソッド（GET/POST/PUT/DELETE/PATCH）で 401 を確認（認可漏れなし）
- マーケットプレイスの asset は `/perl/marketplace/<slug>/asset/<id>/<filename>` で配信され、**slug 部分は検証されない**（任意の slug で同一 asset を取得可能）。ただし `<id>`+`<filename>` の一致が必要で、公開リストに載る画像以外は取得できていない（Low/Info）。

## テストアカウント未確保による制約

- 認証後サーフェス（contacts / jobs / documents / invoices / OAuth authorize / super 系）は未検証。
- 取得には「有料導線（Stripe トークン）」が必要とみられる。`/perl/signup/0/sale_quote` で価格はサーバ管理（yearly $300 / biyearly $500 / lifetime $1700 + 州税）、`plan` パラメータを変えても金額は変わらない（改ざん耐性は確認済み）。
