# WP PHP Preflight for agents and CI

[Agent guide](../docs/agents.md) · [判定仕様](../docs/ja.md) · [Schema](../docs/report.schema.json)

## Test an integration without WordPress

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

Run from the checkout root with the plugin active on an authorized WordPress installation. Pass its absolute path and the target version as arguments, for example `python check.py /srv/wordpress 8.3` after saving this snippet as `check.py`. Use a trusted WP-CLI executable. A WordPress bootstrap loads site code.

~~~python
import subprocess
import sys

site, target = sys.argv[1:]
command = ["wp", "--path=" + site, "php-preflight", "check", "--target=" + target, "--strict"]
report = subprocess.run(command, stdout=subprocess.PIPE)
if report.returncode not in (0, 2, 3):
    sys.exit(1)
verified = subprocess.run(
    [sys.executable, "tools/validate_report.py", "--runtime", "cli", "--target", target, "-"],
    input=report.stdout, stdout=subprocess.PIPE,
)
if verified.returncode != report.returncode or not verified.stdout.strip():
    print("Strict status and report could not be verified.", file=sys.stderr)
    sys.exit(1)
sys.stdout.buffer.write(verified.stdout)
sys.exit(verified.returncode)
~~~

Only a matching result emits the validated summary. Exit 0 covers declared minimums only. Check staging and rollback readiness separately.

## WP-CLIの判定とJSONを照合する

上の例をリポジトリ直下の `check.py` に保存し、実行権限のある環境で `python check.py /srv/wordpress 8.3` のパスと対象バージョンを置き換えて実行します。信頼できるWP-CLIとプラグインの有効化が必要です。WordPressの起動時にはサイトのコードも実行されます。

厳格モードの終了コードとJSONの再判定が一致した場合だけ集計を出力します。不一致や検証失敗は終了コード1です。終了コード0でも、本番更新の前に検証環境での動作と復旧手順を確認してください。
