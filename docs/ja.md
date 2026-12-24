# WP PHP Preflight 日本語ガイド

[AI専用ZIPを入手](https://github.com/trailwww-cell/wp-php-preflight/releases/download/skill-v1.0.6/wp-php-preflight-skill.zip) · [AI向けの手順](https://github.com/trailwww-cell/wp-php-preflight/blob/main/skills/wp-php-preflight/SKILL.md) ・ [専用ZIPの作成とオフライン診断](https://github.com/trailwww-cell/wp-php-preflight/blob/main/tools/README.md#portable-agent-skill)

AI専用ZIPを展開し、`SKILL.md` のあるフォルダで `python tools/self_test.py` を実行します。Python 3.10 以上と jsonschema 4.26.0 が必要です。終了コード0は同梱サンプルの検証成功を示します。サイトへの接続はありません。

[サンプルを試す](https://trailwww-cell.github.io/wp-php-preflight/#ja) ・ [プラグインを入手](https://github.com/trailwww-cell/wp-php-preflight/releases/latest/download/wp-php-preflight.zip)

PHP 7.4以上のWordPressで動作します。事前にバックアップと切り戻し手順を用意し、検証環境でお使いください。

1. 配布用ZIPをWordPressの「プラグイン → 新規プラグインを追加 → プラグインのアップロード」からインストールし、有効化します。
2. 管理者で「ツール → PHP Preflight」を開き、更新先のPHPを入力します。8.3 は 8.3.0 として比較します。
3. 「要件不足」の場合は更新先や対象製品の見直しが必要です。「要確認」は記載なし・判定不能です。最低要件を満たしても、新しいPHPで動く保証はありません。
4. 「更新前の記録を保存」でJSONを保存。検証環境のPHPを切り替え、画面を再読み込みして「更新前の記録を開く」で消えた拡張機能を確認します。
5. 同じページの画像を並べて目視確認し、同じ期間のPHPログの抜粋でエラー・警告・非推奨の出現数を比較します。フォームや決済も実際にテストしてください。印刷からPDFに保存できます。

対象はWordPress本体、有効なプラグイン、必須プラグイン、使用中のテーマと親テーマです。ソース解析やPHPの変更はしません。WordPressが起動不能な場合は画面を使えません。

保存するJSONはPHPバージョン・時刻・拡張機能名のみです。プラグインは外部送信しませんが、同じ管理画面内の別スクリプトから入力が見える場合があります。ログや画像から機密情報を除いてください。PDFにはバージョンと選択した画像が含まれます。共有前に必ず確認してください。

[WP Page Compare](https://github.com/trailwww-cell/wp-page-compare) で更新前後のHTTPステータス、転送先、タイトル、リンク先も比較できます。

## AIや自動テストで使う

「診断JSONを保存」でAIに渡せる結果を出力できます。製品名やバージョンを含みます。画像・ログ本文は含みません。「更新前の記録を保存」は拡張機能比較用の別ファイルです。

WP-CLIからは次のコマンドで同じ形式の結果を取得できます。

~~~sh
wp php-preflight check --target=8.3 --strict
~~~

使い方は `wp help php-preflight check` で確認できます。0.2.1以降では `--no-strict` で通常モードを明示できます。通常モードでは要件不足があっても診断結果の出力に成功すると終了コードは0です。

[AIへの依頼例と判定仕様](agents.md) ・ [サンプルJSON](example.json)

同じ寸法のスクリーンショットを選ぶと変化部分をピンク色で示します。最大1200万画素、各辺16384pxまで。白背景でRGBのいずれかが16を超えて変わった画素が対象です。時刻や広告などの変化も含まれます。

## WordPressに接続せず診断結果を検証する

リポジトリを取得し、Python 3.10以上の仮想環境で実行します。管理画面から保存したファイルを対象にした例です。

~~~sh
python -m pip install jsonschema==4.26.0
python tools/validate_report.py --target 8.3 --runtime web php-preflight.json
~~~

管理画面は web、WP-CLI は cli、サンプルは demo を指定します。形式、指定した出力元と対象バージョン、各判定、集計の一致を確認します。終了コードは0が最低要件を満たす、1が入力不正、2が要件不足、3が要件不足なしで情報不足ありです。ファイルの真正性や実際の動作は保証しません。

## PHP更新の有料相談

WP PHP Preflight は無料で使えます。「最低バージョン不明」は動作しないという意味ではありません。まず提供元の更新履歴を確認し、テスト環境で重要な機能を試してください。

合同会社TRAILでは、更新を妨げるプラグインの調査、テスト環境での動作確認、修正、継続保守を内容に応じてお見積もりします。[PHP更新・保守を相談する](https://trail.llc/contact/?service=maintenance)

相談例「WP PHP Preflight で最低バージョン不明が2件あります。PHP 8.1から8.3に更新しても予約フォームが動くか確認したいです。」

パスワード、バックアップ、ログ、診断結果の全文は送らないでください。プラグイン自体の不具合は、架空のデータで再現手順を添えて GitHub Issues に報告できます。

## 配布前の動作確認

Python 3.10以上とDocker（Linuxコンテナ）を使用します。リポジトリのルートで実行してください。

~~~sh
python -m pip install jsonschema==4.26.0
python tests/contract.py
python tools/build.py
python -m pip install playwright==1.64.1
python -m playwright install chromium
python tests/browser.py
python tests/cli.py
~~~

ブラウザテストでは単体デモと配布用のJavaScript・CSSを使い、架空データでJSON出力、言語切り替え、画像比較、印刷時のログ非表示を確認します。

dist フォルダーに配布ZIPと単体デモを生成します。検証用のWordPressでZIPの中身を読み込み、WP-CLIの終了コードと、同じWordPress環境でブラウザ出力とコマンド出力の各項目の判定が一致することを確認します。初回はコンテナイメージを取得します。既存のWordPressサイトは使用しません。
