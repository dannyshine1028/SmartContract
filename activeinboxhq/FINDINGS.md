# FINDINGS — ActiveInbox Bug Bounty Programme

- Program: https://activeinboxhq.com/bugbounty
- 正本: `Source/activeinboxhq/PROGRAM.md`
- 作業データ: `targets/activeinboxhq/`
- 状態: **提出候補 1 件**（A1。2026-12-17 に Level 3 で実証済み、2026-12-18 に **Triage 実施**して「提出候補」判定を確定。報告書・挨拶文・PoC の 3 成果物を作成済み。**送信は人が実施**）。O1〜O6 は見送り。
- 検証バージョン: Firefox 拡張機能 6.0.47resigned1（AMO 現行, MV2）/ Chrome 拡張機能 **7.12.06**（Web Store 現行, MV3）

---

## A1 — 管理API `user-admin/*` の Broken Function-Level Authorization — **実証済み / 提出候補**

- **Route**: `POST https://api3.activeinboxhq.com/1.0/user-admin/sales-csv`（`api2` でも同一）、`POST /1.0/user-admin/subscriptions/force-ownership-transfer`、`POST /1.0/user-admin/subscriptions/add-time`
- **影響（実証済み）**: 購読 0 件・管理者権限なしの一般アカウントで、
  1. **全社の四半期売出台帳を取得**（`sales-csv` が 200、24,279 bytes、**138 行 / 22 列**。2026-Q1=138行, 2026-Q2=146行, 2025-Q4=146行, 2024-Q1=149行 → 期を自由に指定可）。列は `date, summary, transaction_id, subscription_id, contact_email, gross, tax, fee, nett, tax %, vat_number, ip address, reported country, payment country, country_by_ip, country_discrepancy, has_vat_number, email_domain, email_domain_gross, email_is_personal, vat segment, month`。**`ip address` は 138/138 行、`vat_number` は 15 行**。`contact_email` は 32 文字のハッシュ（不可読）。
  2. **管理者専用機能 `force-ownership-transfer` を実行**（200、`{subscription_id, from_email, to_email, to_id, created_account}` を返す）。対象は `subscription_id` 指定のみ。所有/役割チェックは無い。**検証は自己生成した購読 ID のみに限定**（第三者購読 ID へ実行せず・非破壊原則）。
  3. `user-admin/subscriptions/add-time` も 200（ID ベースの権限外操作）。
- **根本原因**: 認可判定が **クライアント申告の `god_mode` フラグに依存**している。`god_mode:true` + `act_as_email` を入れると **401**（＝サーバはフラグ指定時のみ管理者を要求）、**フラグを付けなければ素通り**（200）。UI 側は `/admin/user/` = 404、`/home` に管理メニューなし → テストアカウントは管理者ではない。
- **漏洩が確認されなかった範囲**: `user-admin/search-emails`（自分のアカウント 1 件のみ返却）、`subscriptions/organisation/listAccounts` / `listSubscriptions`（0 件 = 呼び出し own スコープ）、`account/details`（403 = website token を正しく拒否）。→ 他者データの直接漏洩は**確認されていない**（移管系の ID ベース書込のみが危険）。
- **証拠**: `targets/activeinboxhq/evidence/A1-verified-results.md`（結果表・CSV 構造・再現手順）／`targets/activeinboxhq/evidence/A1-user-admin-bac.md`（観測ログと当初の限界）
- **報告書**: `Result(only BugReport)/activeinboxhq-01-user-admin-broken-function-authorization.md`（VDP の4基準: Business Impact / Steps to reproduce / Visual evidence / Likelihood of Discovery）
- **深刻度の提案**: **Significant**（全取引分の売上・顧客 IP・VAT・購読 ID の漏洩 + 移管 primitive）。第三者購読に対する移管が確認されれば **Major** が妥当。
- **提出前チェック（人間）**: ① 手順2で人間が同じ手順で再現すること（AI 出力の丸写しは不可）

### A1 詳細（テスト設計と結果）

- テストアカウント: `itprosomething@gmail.com`（自作・無料・購読 0 件・管理者なし）
- トークン取得: `POST https://accounts.activeinboxhq.com/webapi/idt`（ログイン済みセッション + CSRF）→ `id_token`。サーバのブートスクリプトは DOM から自己削除する最小実装（`<script id='minimal'>`）で、`apiDomain` / `email` / `api_csrf_token` を含む。
- 検証スクリプト: `targets/activeinboxhq/evidence/verify-user-admin-bac.js`（V1〜V7、SPA の 401/403 自動ログアウトを避けて素の `fetch` を使用）
- 実行結果: V1=200（自分の 1 件のみ）、V2/V3（god_mode 付き）=401、V4（god_mode 付き sales-csv）=401、V5（god_mode 付き listAccounts）=401、V6（god_mode 付き transfer / 存在しない ID）=401、参照 `subscriptions/list`=200 / `account/details`=403、`/admin/user/`=404
- **god_mode なしの追試**: `sales-csv quarter=2026-Q1` = **200 / 138 行**、`listAccounts`=200/0件、`search-emails`=200（自分のみ）、`force-ownership-transfer`（存在しない ID）=**500**（認可前の例外）、`add-time`（自分の ID）=200、`move-email`=500
- 後始末: 検証用購読（ID 124839）は `subscriptions/delete` で削除済み（200）


## A1 Triage 記録（2026-12-18 実施・Claude.md §0.5-4 / §0.5-5 / triage-validation）

### 0.5-1 影響仮説（着手時の暫定重大度）

> 購読ゼロ・管理者権限なしの一般アカウントが、ActiveInbox 全体の四半期売出台帳（顧客 IP・VAT・取引額・購読 ID）を読み出し、購読の所有権移管・利用時間加算という管理操作まで実行できる。→ 着手時は暫定 **Significant**、実測後は **Significant**（条件付き Major の論点を併記）。

**影響の一次根拠（プログラム）**: Privacy Data Record は Email/Name=Minor、Email cache=Significant、Email Notes & Sub Tasks=Significant を指定。A1 が扱うデータ（売上・IP・VAT・購読 ID）は同 Record に明記がないため、**impact による評価**（"what can actually be done … and what is the consequence to … ActiveInbox as a viable service provider"）が適用される。

### 0.5-2 Informative になりやすい条件（4 項目すべて該当せず）

| 条件 | 判定 | 根拠 |
|---|---|---|
| (a) 想定どおりの特権操作に依存 | **該当せず** | 逆である。*前提とすべき*特権操作（管理者権限）が，本来なら拒否される一般アカウントに対してそのまま通っている |
| (b) 本番で使われていない前提に依存 | **該当せず** | `sales-csv` は本番の四半期レポート機能そのもの（UI 説明「Generates a CSV report for the previous complete quarter」） |
| (c) 現行の値・設定では到達不能 | **該当せず** | 2026-12-18 に一般アカウントで再実証（200 / 24279 bytes / 138 行 / 22 列）。期を自由に指定可能 |
| (d) 規約が認める具体的影響を示せない | **該当せず** | 全社売上・顧客 IP・VAT・購読 ID の流出と、管理者専用操作の一般実行を HTTP 応答で実証済み |

### 0.5-3 到達可能性ラダー

| ラダー | 充足 | 根拠 |
|---|---|---|
| **R1・権限** | **充足** | 起点は**普通の無料アカウントのみ**（Google ログイン 1 回）。管理者権限・購読・支払い手段は一切不要。テストアカウントは「購読なし・管理メニューなし・`/admin/user/`=404」で非管理者であることを確認 |
| **R2・対象環境** | **充足** | 本番 `https://api3.activeinboxhq.com` / `https://api2.activeinboxhq.com`（公式 Web クライアントが v7 で実際に使用）中。現行 Chrome 拡張 v7.12.06 / 現行 accounts SPA（`app-CQr99LxD.js`）が参照する経路と一致。非ステージング・非開発環境 |
| **R3・第三者への影響** | **充足（A1-1）** | CSV 138 行に**他顧客の `ip address`（138/138）・`vat_number`（15）・企業 `email_domain`・取引額・`subscription_id`** が含まれる。これは ActiveInbox 自身の秘密ではなく、顧客側の識別子である。加えて「購読ゼロの一般アカウントが管理 API を呼べる」こと自体が、他の利用者が本来使えないはずの操作を一般利用者に開放している。**A1-2 のみ**、他者の購読に対する実影響は未実証（§0.5-4 の「影響の範囲」に明記し、報告書でも推測と区別） |

### 0.5-4 影響の証明に必要な項目（主張单位）

#### A1-1 「一般アカウントが全社の四半期売出台帳を取得できる」

| 必須項目 | 内容 |
|---|---|
| 期待される動作 | `user-admin/*` は管理者に限定されたルートであり、一般利用者は呼び出せない。根拠: ルート名（`user-admin`）、同ルートは `god_mode` フラグ指定時にサーバ側で管理者判定を行い 401 を返す（フラグ指定=管理者要求を実装している証拠）、accounts SPA には一般利用者に当該ルートを公開する UI が存在しない（`/admin/user/`=404、管理メニューなし） |
| 対象と成立条件 | 観測: 2026-12-17（初回）・2026-12-18（PoC 再実証）。スコープ: `api3.activeinboxhq.com/1.0/user-admin/sales-csv`、本番・現行 v7 経路（`app-CQr99LxD.js` が同パスを参照）。主体: 購読 0 件・管理者なしの一般アカウント `itprosomething@gmail.com`。必要な利用者操作: Google でのアカウント作成のみ |
| 実際の観測と対照 | **期待結果**（非管理者なら 401/403）と**実際の結果**（200 + CSV）の対照を同一ヘッダ・同一ボディで取得。god_mode あり → **401 `{"message":"Unauthenticated."}`**、god_mode なし → **200 + CSV**（`Accept: application/json` 未指定だと 401 は HTML 500 ページとして描画されるため、ヘッダを揃える）。2026-Q1=138 行 / 2025-Q4=146 行 / 2026-Q2=146 行 / 2024-Q1=149 行 |
| 影響の範囲 | 観測: 1 四半期 138 行（2026-Q1）で `ip address` 138/138、`vat_number` 15/138、`gross`/`tax`/`fee`/`nett`/`tax %`/`subscription_id`/`transaction_id`/`email_domain`/`email_domain_gross`/`country_by_ip`/`vat segment` の一部または全部、合計 22 列。`contact_email` は 32 文字ハッシュ（不可読）。**推定**: 同形式が全四半期で取得可（4 四半期で実証、実値は未測定）。**未確認**: 対象顧客の実データの内容・件数は本報告に添付していない |
| 証拠ファイル | `targets/activeinboxhq/evidence/A1-verified-results.md`（結果表・列構造・再現手順）／`targets/activeinboxhq/evidence/A1-user-admin-bac.md`（観測ログ）／`Result(only BugReport)/activeinboxhq-01-poc.sh`（第三者が再実行できる PoC、2026-12-18 に 200 / 146 行を実測）／`Result(only BugReport)/activeinboxhq-01-user-admin-broken-function-authorization.md` §3 |
| 適格性と判断 | Level 3 充足・R1/R2/R3 充足。Exclusions 5 項（404/既知公開ファイル・Clickjacking・匿名フォーム CSRF/ログアウト・非機密エラー・blog ホスト）**にいずれも該当せず**。重大度 **Significant** を提案（理由: 全社商用データ（売上・顧客 IP・VAT・購読 ID）の流出が、無料アカウント作成のみで到達可能）。条件付き Major（データが全社規模かつ無制限の四半期指定ができる点）。**判断: 提出候補** |

#### A1-2 「管理者専用の書込機能が一般ユーザーで実行できる」

| 必須項目 | 内容 |
|---|---|
| 期待される動作 | `user-admin/subscriptions/force-ownership-transfer` および `add-time` は管理者に限定された**変更**操作であり、非管理者呼び出しは 401/403 で拒否されるべき。対象購読の所有関係確認も行うべき |
| 対象と成立条件 | 観測: 2026-12-17。主体: 前述の一般アカウント。対象: **自己生成した**購読 ID 124839（非破壊原則により第三者 ID は未使用） |
| 実際の観測と対照 | `force-ownership-transfer`（`{"subscription_id":124839,"to_email":"<自>"}`）→ **200**、body `{"subscription_id","from_email","to_email","to_id","created_account"}`。`add-time`（`{"subscription_id":124839,"seconds":3600}`）→ **200**。対照: god_mode 付き同一操作 → **401**（認可前の審査が存在することを示す）。存在しない ID の transfer → **500**（ID 検証を通らない例外） |
| 影響の範囲 | 観測: 所有関係の確認なしで管理操作が実行され、応答には `from_email`（移管元メールアドレス）が含まれる。**承認された主張は「一般アカウントが管理者専用操作を呼べる」ことのみ**。**未確認**: 他者の購読 ID に対する効果（テスト未実施。報告書でも推測と明記） |
| 証拠ファイル | `targets/activeinboxhq/evidence/A1-verified-results.md`（表 C・対照表 H）／報告書 §1-2・§2-B |
| 適格性と判断 | Level 3 充足（認可制約の違反を自分のデータで実証）・R1/R2 充足・R3 は**部分**（第三者への影響未実証のため、主張を「一般アカウントからの管理者操作の実行可能性」に限定）。Exclusions に該当せず。**判断: 提出候補**（A1-1 と同じ根本原因・同じ報告に含める） |

#### A1-3 「search-emails / organisation 系で他者データ漏洩」（参考・**見送り**）

| 必須項目 | 内容 |
|---|---|
| 実際の観測 | `user-admin/search-emails` → 200 だが**自分の 1 件のみ**。`subscriptions/organisation/listAccounts` / `listSubscriptions` → 200 / **0 件**（呼び出し own の組織にスコープ）。`GET /1.0/account/details` → **403**（website token を正しく拒否） |
| 適格性と判断 | 他者データの漏洩なし → **見送り**（想定どおりのスコープ動作）。同じ欠落の副産物として報告書 §1 に「漏洩が確認されなかった範囲」として明記 |

### 7-Question Gate（2026-12-18）

| # | 質問 | 判定 | 根拠 |
|---|---|---|---|
| Q1 | 今すぐ攻撃できるか（手順化可能か） | **Yes** | ① Setup: 無料アカウント 1 つのみ（Google ログイン）② Request: `POST /1.0/user-admin/sales-csv` + `Authorization`（JSON オブジェクト、`god_mode` **なし**）+ `{"quarter":"2026-Q1"}` ③ Result: **200 / 22 列 / 138 行**（`ip address` 138/138、`vat_number` 15/138）④ Impact: 全社商用データ流出＋管理者専用操作の実行 ⑤ Cost: 時間 10 分・資本 $0 |
| Q2 | 影響はプログラムの受理対象か | **Yes** | Exclusions 5 項に不該当。impact 基準（ActiveInbox への帰結）で評価。重大度 Significant を提案 |
| Q3 | 根本原因は対象資産か | **Yes** | `api3/api2.activeinboxhq.com` は公式 Web クライアント（v7.12.06 拡張・accounts SPA）が参照する本番資産。第三者サービスではない |
| Q4 | 攻撃者が現実的に取得できない特権が必要か | **No**（=有効） | 必要な権限は「一般アカウント」だけ。UI にも API にも管理者権限の入手経路は不要 |
| Q5 | 既知・重複・想定どおりの問題か | **No**（重複なし） | 2026-12-18 検索: プログラム公開ページ・CVE レコード・bugbounty.fyi を確認。**CVE-2026-82808**（ActiveInbox 拡張のハードコード Google OAuth client secret、Chrome ≤7.10.24、CVSS 7.5、2026-08-31 公開、Deferred）は**別レイヤー・別根本原因・別修正範囲**（拡張内の埋め込み秘密 vs API のサーバ側認可欠落）。本件に一致する既知の公開記録は無し。レポートは §7 に重複チェックを明記して提出 |
| Q6 | 証拠は主張した影響を立証するか | **Yes（A1-1 は直接立証）／部分（A1-2）** | A1-1 は応答内容そのものが影響の証拠になる（実際に読めた）。A1-2 は「一般アカウントで管理者操作が通る」までを直接立証し、他者への影響は未実証として記述を制限 |
| Q7 | 既知無効の bug クラスか | **No** | NEVER SUBMIT LIST に該当せず。条件付有効（要チェーン）クラスでもない（データが応答で直接取得できる） |

**追加確認（実施日）**: 2026-12-18 に `https://www.activeinboxhq.com/bugbounty` を再取得 → **"on hold" 表記なし**、"Please submit the report to support@activeinboxhq.com …" の受理案内あり。Targets/Restrictions/Rewards/Exclusions/Report Criteria は 2026-12-15 記録と同一。（CVE-2026-82808 に記録された 2026-08-31 時点の "programme is on hold" 表明は、現在は解消しているように見える。**提出時に一言確認する**。）

### 4 Pre-Submission Gates

| Gate | 結果 | 根拠 |
|---|---|---|
| Gate 0 Reality Check | **PASS** | 実際の HTTP リクエストで実証（コード読解のみではない）。スコープ=本番。ゼロからの再現が可能（手順は報告書 §2 に記載） |
| Gate 1 Impact Validation | **PASS** | 「何ができるようになったか」= 全社売上台帳の読出し＋管理者専用操作の実行。被害者は ActiveInbox 自身（顧客 IP・VAT・売上）と他の顧客。匿名・追加権限は一切不要 |
| Gate 2 Deduplication | **PASS** | Q5 のとおり。CVE-2026-82808 との非重複根拠をレポート §7 に記載 |
| Gate 3 Report Quality | **PASS** | タイトル=「[Bug Class] in [Endpoint] allows [actor] to [impact]」形式、copy-paste 可能な curl、200 応答の実データ（件数・列・充填数）を视觉的証拠として提示、重大度はプログラムの表にマッピング、修正案 4 項目、"could potentially" / "may allow" 不使用 |

### 最終判断（§0.5-5）

| 主張 | 判断 | 次の扱い |
|---|---|---|
| A1-1 全社四半期売上台帳の漏洩 | **提出候補** | `Result(only BugReport)/activeinboxhq-01-user-admin-broken-function-authorization.md`（重大度 **Significant**）。送信は人が実施 |
| A1-2 管理者専用書込機能が一般ユーザーで実行可能 | **提出候補** | 同一レポート §1-2 に「一般アカウントからの実行可能性」として記載。他者への影響は**記述しない** |
| A1-3 search-emails / organisation 系の他者漏洩 | **見送り** | 報告書 §1 に「漏洩が確認されなかった範囲」として明記 |

**未確認事項（提出時に開示する）**: ① 他者購読 ID に対する transfer の実効果（未実施・非破壊原則）② CSV 対象期間の全体件数（4 四半期のみ実測）③ `move-email` は 500（機能不備の可能性。影響未確定・報告書に报告中）④ 一般アカウントからの POC 実行時に配布されたトークンの失効（言及済み）

---

## 検証サマリ（2026-12-15）

| # | 主題 | 判定 | 根拠 |
|---|---|---|---|
| O1 | CONSUMER_SECRET 平文埋め込み | **見送り** | 現行サーバ（api2/api3）は偽 `IBF:simple`（偽 MD5 secret）を一貫して 401 拒否。且つ v7 Chrome 版では旧認証自体が廃止（PKCE + `IBF:temporarytokenized` に移行） |
| O2 | レガシー `*_ws.php` の GET 資格情報送信 | **見送り** | `login_ws.php` / `create_trial_ws.php` 等 12 エンドポイントはサーバ側廃止（全 404）。現行クライアント（v7）から当該経路は消失 |
| O3 | `http://` 平文参照残存 | **見送り** | v6 の平文 URL は全てサーバ側 301→https。認証情報は平文 hop に乗らない（v6 は 301 後に到達する https へ再送）。v7 では平文参照 0 件 |
| O4 | `web_accessible_resources` 公開 | **見送り** | v6 の 293 件は画像/CSS/JS のみ。`env.json`=`{"install_source":"activeinbox"}`、`default-prefs.json` は無害。実ファイル欠落 0。v7 では WAR=1 件に縮小 |
| O5 | CORS `*` + credentials 同時送出 | **見送り** | RFC 不整合だがブラウザが credentials 付き cross-origin read を遮断。実用悪用不可（プログラム除外基準「実害なし」相当） |
| O6 | モバイルアプリの OAuth トークンサーバ保管 | **見送り** | 新 Claude.md §0.1 でモバイルアプリ本体は対象外。確認のみ |
| **A1** | **管理API `user-admin/*` の Broken Function-Level Authorization** | **提出候補** | 2026-12-17 実証: 一般ユーザー（購読 0 件・管理者なし）で `user-admin/sales-csv` が 200・**全社 138 行/22 列**、任意四半期を取得可。`force-ownership-transfer` / `add-time` も 200 で実行可（対象は自分のテスト購読 ID のみ）。根本原因 = 認可判定がクライアント申告 `god_mode` フラグに依存（フラグなし=素通り / フラグあり=401）。証拠: `targets/activeinboxhq/evidence/A1-verified-results.md`、報告書: `Result(only BugReport)/activeinboxhq-01-user-admin-broken-function-authorization.md` |

## O1 — API 認証シークレット平文埋め込み — **見送り**（動的検証で否定）

- **影響仮説**（提出時の案）: 拡張機能 v6 JS の `CONSUMER_SECRET`（`j93jfgkefegeargaa3f3fgaga9ajisdf`）平文埋め込み + `IBF:simple secret="<md5(password)>"` 方式により、 secret 総当たりで任意アカウントになりすます可能性。
- **検証**（2026-12-15、読み取り専用）:
  - 偽 `google_jwt` Authorization（偽 id_token / `god_mode: true` / `act_as_email` 付き）→ `/1.0/subscriptions/list`, `/1.0/user-admin/search-emails`, `/1.0/subscriptions/create-draft` 等すべて **401 Unauthenticated**。
  - 偽 `IBF:simple`（任意 email + 偽 MD5 + 正規 consumer_key）→ api2/api3 の `/1.0/account/details`, `/1.0/threads/metadata/order` すべて **401**。
  - `god_mode`/`act_as_email` は Authorization ヘッダ内のクライアント生成 JSON だが、サーバ側で id_token 検証後に無視される（偽トークンでは 401）。→ **サーバ側検証は有効**。
- **v7 での設計改善**: Chrome 7.12.06 は PKCE（S256）+ `/1.0/login/client-id-token-with-auth-code` + `IBF:temporarytokenized token="<email>",temporarytoken="<token>",client="browser_extension"`。MD5 パスワード方式は完全廃止。
- **残余リスク**: なし（評価限界: 正規アカウントでのトークン発行後の挙動は未検証。TOTP 待ち）。
- **状態**: 見送り（§0.5-5: 影響仮説が実証で否定された）

## O2 — レガシー `*_ws.php` の GET 資格情報送信 — **見送り**（サーバ側廃止で消失）

- **影響仮説**: `create_trial_ws.php` が平文 password を GET、`login_ws.php`/`write_note_ws.php` 等が `passwordHash=md5(password)` を GET クエリで送出 → ログ/Referer 残留。
- **検証**（2026-12-15）: `login_ws.php`, `create_trial_ws.php`, `reset_password.php`, `whynosetup_ws.php`, `stats/lean_learn/set_experiment_ws.php`, `stats/surveys/survey_ws.php`, `log/clientapp/log_error_ws.php`, `stability/mp_ws.php`, `tour.php`, `opt_out_autoreply.php` → **全 404**（`/account/` は空 200 のみ）。サーバ側でレガシー面が廃止済み。
- **状態**: 見送り（到達するサーバが存在しない = 影響 0）

## O3 — `http://` 平文参照 — **見送り**

- **検証**: v6 の `http://www.activeinboxhq.com/...` 参照（help.php, reset_password.php, privacy.php, install.php, survey.php 等）は全てサーバ側 **301 → https** 同一パス。`login_tmp_code` を URL に埋める呼び出しは v6 に存在するが、実送信は 301 後の https になる（平文 hop にはコードは乗らない= 301 応答自身に Location として乗るが、当該 hop に認証 Cookie/トークンは送信されない）。v7 では `http://` 参照 **0 件**（CSP `connect-src 'self' https://...`）。
- **残余**: `strict-transport-security: max-age=1`（無効同義）は残るが、実害経路なし。
- **状態**: 見送り

## O4 — `web_accessible_resources` — **見送り**

- **検証**: v6 WAR 293 件 = 実ファイル欠落 0、秘密情報を含むファイルなし（`.json` は `env.json`/`default-prefs.json` のみで無害）。v7 は WAR **1 件** + MV3 厳格 CSP（`default-src 'none'`）。
- **状態**: 見送り

## O5 — CORS ヘッダ不整合 — **見送り**

- `access-control-allow-origin: *` + `access-control-allow-credentials: true` 同時送出（www の静的ルート）。RFC 不整合だがブラウザが遮断するため悪用不可。API パス（api2/api3）には CORS ヘッダなし。
- **状態**: 見送り（実害なし）

## O6 — モバイルアプリ OAuth トークンサーバ保管 — **見送り**

- `/security` 記載の通りだが、モバイルアプリ本体は新 Claude.md §0.1 で対象外。確認済み・着手せず。

---

## 新規観察（脆弱性候補に至らなかった事実、記録用）

- **Chrome 現行 = 7.12.06（MV3）**: Firefox（6.0.47resigned1, MV2）と大幅に世代差。v7 認証は PKCE + 一時トークン（`IBF:temporarytokenized`）。`getTemporaryToken` はメモリ内キャッシュのみ、401 時に再認証。設計は健全。
- **新ホスト 2 件**（公開到達確認済み）:
  - `api3.activeinboxhq.com`（Heroku `stark-rooster-…`）— v7 の既定 API ルート（`getActiveInboxApiRoot` の `current=="3"` 時）。api2 と同一の 401/404/405 挙動。
  - `userstate.activeinboxhq.com`（Heroku `basic-sands-…`, Express/Node）— 未認証では `Cannot GET /`（404）のみ。v7 バンドル内で参照されるがエンドポイントは不明（要アカウント）。
- **未認証ルート発見**（405/401 オラクル）: `/1.0/login/client-id-token-with-auth-code`（POST, 認証不要 = トークン交換）、`/1.0/login/create-trial-id-token`（POST, 認証不要 = trial 作成。**Google id_token 必須**）、`/1.0/login/temp-code`（POST）。`/anon/auth-code-for-client-id-token/…`（PKCE 開始）は api2/api3 とも 404 → v7 が参照する実 URL は未同定（`BASE_DOMAIN_2/3` の解決次第）。
- **`login_tmp_code` の URL 埋め込み**（v6）: `https://www.activeinboxhq.com/help.php?goto=manage&login_tmp_code=<code>` 形式。v6 の該当リンクは https + サーバ 301 経由。**temp-code の単一用途性・有効期限は未検証**（正規アカウントでの発行が必要 = TOTP 待ち）。残検証価値あり（temp-code が複数回使えるならアカウント乗っ取りに接続する可能性）。
- **`accounts.activeinboxhq.com` の Web API クライアント**（React app）: `Authorization: JSON({"type":"google_jwt",…,"god_mode":true,"act_as_email":…})` を `apiDomain + "/1.0/user-admin/*"` へ送る管理 UI を含む（`adminSearchEmailsByPattern`, `adminForceOwnershipTransfer`, `adminGenerateSalesCsv` 等）。apiDomain は `/webapi/idt`（ログイン済みセッション + CSRF token 必要）の応答で供給される。**認証済みユーザーに対する `user-admin/*` の認可検査（通常ユーザーが admin ルートを叩けるか）は未検証 = 残検証価値あり（TOTP 後に最優先で確認）**。

## 残検証（2026-12-17 時点）

1. ~~A1 の V1〜V7 判定~~ → **完了**（結果は上表と `targets/activeinboxhq/evidence/A1-verified-results.md`）。
2. **A1 送信前**: 人間が報告書の手順2で同一の再現を行い、Level 3（不変条件の違反）を自分で確認してから `support@activeinboxhq.com` へ送信（§6: 送信は人が実施）。
3. `/1.0/login/temp-code` の発行→再利用（単一用途性）— 未検証。
4. 拡張 API の横方向認可（自分以外の email を token に指定した場合の挙動）— 未検証。
5. `userstate.activeinboxhq.com` の実エンドポイント特定 — 未検証。
6. A1 の書込系（`force-ownership-transfer` / `add-time`）を**第三者購読 ID**で検証する場合は、**非破壊が保てる範囲**（例: 実 ID の応答コード比較のみで移管を実行しない）で行うこと。現状は自己データでの実証のみ。

> 2026-12-17 追記: 先行ランの 401/403 により SPA の自動ログアウト（`logout-form.submit()`）でセッションが失効したが、Google ログイン再実施により復旧し、A1 の実証は完了した。

## 検証していない事項

- 正規アカウントでの書き込み操作（notes, folders, threads）— 未実施（アカウント未作成）
- `IBF:temporarytokenized` トークンの有効期限・紐付け（device_session）— 未検証
- モバイルアプリ — 対象外（§0.1）
