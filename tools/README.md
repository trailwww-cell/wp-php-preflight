# WP PHP Preflight for agents and CI

[Agent guide](../docs/agents.md) · [判定仕様](../docs/ja.md) · [Schema](../docs/report.schema.json)

## Test an integration without WordPress

From the source checkout, Python 3.10+ with jsonschema 4.26.0 can run the example below.

## Portable agent skill

[Download the agent ZIP / AI専用ZIP](https://github.com/trailwww-cell/wp-php-preflight/releases/download/skill-v1.0.1/wp-php-preflight-skill.zip) · Requires Python 3.10+ and jsonschema 4.26.0.

To build from source, review the [skill](../skills/wp-php-preflight/SKILL.md) and run `python tools/build_skill.py` from the repository root. Extract `dist/wp-php-preflight-skill.zip` and open the extracted wp-php-preflight folder. Run the command below before registering that folder with a compatible agent. The WordPress upload is a separate download.

自分で作成する場合はソース一式の最上位で `python tools/build_skill.py` を実行します。生成された `dist/wp-php-preflight-skill.zip` を展開し、wp-php-preflight フォルダで次のコマンドを試してください。終了コード 2 はサンプルに PHP 8.4 が必要な項目があるためです。対応するAIには展開したフォルダを登録します。WordPress にアップロードする ZIP は別です。

~~~sh
python tools/validate_report.py --runtime demo --target 8.3 docs/example.json
~~~

Use a numeric target such as `8.3` or `8.3.12`. A wildcard like `8.x` exits with status 1 before the validator reads a file or waits for stdin.

更新先は `8.3` や `8.3.12` のように数字で指定します。`8.x` などを指定すると、ファイルや標準入力を読み込む前に終了コード 1 を返します。

## Capture the demo result

Run this from the checkout root with Python 3.10+ and jsonschema 4.26.0. The [sample](../docs/example.json) contains a deliberate blocker. The validator exits 2, so a shell configured to stop on errors may stop before reading the JSON. This Python check captures both results and exits 0 only when the demo behaves as expected.

~~~python
import json
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "tools/validate_report.py", "--runtime", "demo",
     "--target", "8.3", "docs/example.json"],
    stdout=subprocess.PIPE,
)
expected = {
    "runtime": "demo",
    "target": "8.3",
    "summary": {"below_minimum": 1, "unknown": 1, "meets_minimum": 2},
}
if result.returncode != 2 or json.loads(result.stdout) != expected:
    sys.exit("Unexpected demo result")
print("Demo passed")
~~~

Use full option names. Run `--help` by itself. For a filename starting with a dash, use a relative path such as `./--help`.

オプション名は省略せず、ヘルプは単独で実行します。ハイフンで始まるファイル名には先頭に ./ を付けてください。

Only the demo expects a blocker. For a real upgrade check, preserve the validator's status and keep diagnostics on stderr separate from JSON.

On exit 1, stop the upgrade check. For `cannot read input`, check the file path and permissions. For `cannot decode JSON`, capture a complete export with stderr separate. For `schema mismatch`, compare the export format with [the schema](../docs/report.schema.json). For `cannot load report schema`, restore that file alongside the tool.

## WordPressなしで連携を試す

[上のPython例](#test-an-integration-without-wordpress)は、Python 3.10以上と jsonschema 4.26.0 を使い、リポジトリのルートで実行します。架空の4件のうち、要件不足1件、要件不明1件、最低要件を満たすもの2件です。検証ツールが終了コード2を返し、集計も一致すると、例のプログラムは Demo passed と表示して終了コード0を返します。

実際の診断では検証ツールの終了コードをそのまま扱ってください。0は全件が申告された最低要件を満たす場合、1は入力不正や検証失敗、2は要件不足あり、3は要件不足がなく要件不明ありです。エラー出力はJSONと分けて読み取ります。

終了コード1では更新判定を中断します。`cannot read input` ならファイルの場所と読み取り権限を確認し、`cannot decode JSON` ならエラー出力を分けて再取得します。`schema mismatch` なら出力形式を[スキーマ](../docs/report.schema.json)と照合し、`cannot load report schema` ならスキーマファイルを元の場所に戻します。

## Verify a strict WP-CLI result

Run `python tools/check.py --help` to inspect prerequisites and exit codes without loading WordPress. Run [check.py](check.py) with the absolute path of an authorized WordPress installation and the target PHP version. Activate the plugin first and use a trusted WP-CLI executable. A WordPress bootstrap loads site code.

~~~sh
python tools/check.py /srv/wordpress 8.3
~~~

If WP-CLI exits with an unexpected status, the wrapper reports that status on stderr and exits with 1. Treat the result as unavailable even if WP-CLI printed JSON.

On multisite, append `--url=https://example.org/site/` with the authorized site URL. Use an HTTP or HTTPS URL without credentials, query or fragment. Confirm the site separately. The JSON summary omits the URL and the inventory includes installed plugins, even inactive ones.

Only a matching result emits the validated summary. Exit 0 covers declared minimums only. Check staging and rollback readiness separately.

## WP-CLIの判定とJSONを照合する

`python tools/check.py --help` で、WordPressを起動せずに必要な環境と終了コードを確認できます。実行権限のある環境で `python tools/check.py /srv/wordpress 8.3` のパスと対象バージョンを置き換えて実行します。信頼できるWP-CLIとプラグインの有効化が必要です。WordPressの起動時にはサイトのコードも実行されます。

WP-CLI が想定外の終了コードを返すと、ツールは元のコードを標準エラーに表示し、1 で終了します。WP-CLI が JSON を出力していても、診断結果は未確認として扱ってください。

マルチサイトでは末尾に `--url=https://example.org/site/` を追加し、利用を許可されたサイトのURLに置き換えます。認証情報、クエリ、フラグメントを含まないHTTPまたはHTTPSのURLを使ってください。集計にはURLが含まれないため、対象サイトは別途確認・記録してください。無効化中のプラグインも診断対象です。

厳格モードの終了コードとJSONの再判定が一致した場合だけ集計を出力します。不一致や検証失敗は終了コード1です。終了コード0でも、本番更新の前に検証環境での動作と復旧手順を確認してください。
