# 1inch Web — HackenProof Bug Bounty

| 項目 | 内容 |
|------|------|
| 案件 | 1inch Web — HackenProof Bug Bounty |
| プラットフォーム | HackenProof |
| 公式 | https://hackenproof.com/programs/1inch-web （確認: 2026-12-22 JST） |
| 種別 | 有償バグバウンティ（$100〜$50,000） — Web / DEX |
| スコープ | `1inch.com`（Web, Critical まで）、`1inch.network`（Web, Critical まで）、`blog.1inch.com`（Web, Medium まで） |
| 提出条件 | HackenProof 経由、Reputation 100 以上、PoC 必須、開示禁止（要明示許可） |

## In-scope Vulnerabilities（要約）

- ビジネスロジック欠陥
- RCE / インジェクション / SSRF / CSRF / XSS
- サプライチェーン攻撃
- 暗号処理の欠陥
- その他、具体的な金銭的損失につながる脆弱性（裁量）

## Out-of-scope / 除外（抜粋）

- スコープ外ドメイン / インフラ（DNS, SPF, DMARC 等）
- DoS/DDoS、レートリミット単体、古いブラウザ依存の問題
- 単なるバナー・バージョン表示、詳細エラーメッセージ単体
- Self-XSS、ログイン/ログアウト CSRF、弱 CAPTCHA、OPTIONS/TRACE 有効など
- Open redirect 単体（チェーンでの Impact 証明がないもの）
- 自動スキャナ出力のみ、AI 生成レポート

## Program Rules（抜粋）

- 自動スキャン結果だけの提出は不可。PoC 付きの人手による検証が必須。
- 他ユーザのデータへアクセスしたり改変しないこと。
- 非本番環境での脆弱性は High まで。
- 試験はスコープ内に限定し、サービスの可用性を損なう行為・DoS は禁止。
- すべての情報と脆弱性は **組織の書面による許可なく公開してはならない**（完全な非公開）。

## このワークスペースでの前提

- Claude.md §0 に従い、Web2（フロントエンド / API / 管理 UI）を主対象とし、スマートコントラクトやチェーンレベルの検証はローカルフォーク以外では行わない。
- テストアカウントが必要な場合は、`Claude.md` 0-8 に定義されたメールアドレス・パスワードを利用して登録するが、1inch 側 ToS に従う範囲にとどめる。
- 自動スキャナは補助として最小限にとどめ、提出候補は手動検証と PoC によって Level 3 を満たすもののみとする。

## 現状メモ

- 着手直後。まだ 1inch.com / 1inch.network / blog.1inch.com の軽量リコンのみ。提出候補なし。

