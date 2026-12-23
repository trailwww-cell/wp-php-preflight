# WP PHP Preflight for agents and CI

[Agent guide](../docs/agents.md) · [判定仕様](../docs/ja.md) · [Schema](../docs/report.schema.json)

## Portable agent skill

[Download the agent ZIP / AI専用ZIP](https://github.com/trailwww-cell/wp-php-preflight/releases/download/skill-v1.0.6/wp-php-preflight-skill.zip) · Requires Python 3.10+ and jsonschema 4.26.0.

Both ZIPs contain a folder named `wp-php-preflight/`. Extract them into separate directories so their files stay separate. Only upload `wp-php-preflight.zip` to WordPress. Keep the agent files outside the web root.

どちらの ZIP も展開すると `wp-php-preflight/` フォルダができます。ファイルが混ざらないよう、展開先を分けてください。WordPress にアップロードするのは `wp-php-preflight.zip` のみです。AI 専用のファイルはウェブ公開フォルダの外に置いてください。

| ZIP | Example path after extraction / 展開後のパス例 |
| --- | --- |
| `wp-php-preflight-skill.zip` | `agents/wp-php-preflight/SKILL.md` |
| `wp-php-preflight.zip` | `plugins/wp-php-preflight/wp-php-preflight.php` |

Extract the download, open the folder containing `SKILL.md`, and review its instructions. Use Python 3.10+ in an isolated environment. The demo runs locally without WordPress or credentials. If the dependency is missing, install it in that environment with `python -m pip install jsonschema==4.26.0`.

ダウンロードした ZIP を展開し、`SKILL.md` のあるフォルダを開いて手順を確認します。Python 3.10 以上の仮想環境で、必要に応じて `python -m pip install jsonschema==4.26.0` を実行してください。デモには WordPress もログイン情報も不要です。

Run `python tools/self_test.py` for an offline installation check. It takes no arguments and exits 0 only if the bundled demo returns the expected blocker and counts. This tests the agent tools without loading a site.

展開したフォルダで `python tools/self_test.py` を実行すると、サンプルの終了コードと集計を自動で照合します。終了コード0はツールの動作確認に成功したことを示します。実際のサイトの更新可否は判定しません。

To inspect the underlying demo result directly / デモの判定結果を直接確認する場合

~~~sh
python tools/validate_report.py --runtime demo --target 8.3 docs/example.json
~~~

**Expected result** — Exit 2 with one blocker, one unknown and two items meeting their minimums. Sample Booking requires PHP 8.4. This is a fictional report. Use the [Python example below](#test-an-integration-without-wordpress) if your automation treats every nonzero exit as a failure.

**期待する結果** — 終了コード 2、要件不足 1 件、不明 1 件、最低要件を満たすもの 2 件です。架空の Sample Booking が PHP 8.4 を必要とするためです。終了コード 0 が必要な動作確認には、下の Python 例を使います。

Register the extracted folder with a compatible agent after checking the result. For a source build, run `python tools/build_skill.py` at the checkout root and extract `dist/wp-php-preflight-skill.zip`. The WordPress upload is separate.

確認後、対応する AI に展開したフォルダを登録します。ソースから作成する場合はリポジトリ直下で `python tools/build_skill.py` を実行し、`dist/wp-php-preflight-skill.zip` を展開します。WordPress にアップロードする ZIP は別です。

Use a numeric target such as `8.3` or `8.3.12`. A wildcard like `8.x` exits with status 1 before the validator reads a file or waits for stdin.

更新先は `8.3` や `8.3.12` のように数字で指定します。`8.x` などを指定すると、ファイルや標準入力を読み込む前に終了コード 1 を返します。

## Test an integration without WordPress

Run this from the extracted folder or checkout root with Python 3.10+ and jsonschema 4.26.0. The [sample](../docs/example.json) contains a deliberate blocker. The validator exits 2, so a shell configured to stop on errors may stop before reading the JSON. This Python check captures both results and exits 0 only when the demo behaves as expected.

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

### PowerShell 7 demo / PowerShell 7 での動作確認

Run this block in the extracted folder containing SKILL.md. The sample deliberately includes one blocker. Keep the native error preference local so PowerShell can read the JSON even when the validator exits 2.

AI専用ZIPを展開して SKILL.md のあるフォルダで実行します。サンプルには要件不足が1件あるため、終了コード2と集計の両方を確認します。Demo passed はサンプルの検証成功を表します。実際のサイトで終了コード2が出た場合は、PHP更新を進める前に要件不足を解消してください。

~~~powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $raw = python tools/validate_report.py --runtime demo --target 8.3 docs/example.json
    if ($LASTEXITCODE -ne 2) { throw "Unexpected demo exit code $LASTEXITCODE" }
    $report = $raw | ConvertFrom-Json
    if ($report.runtime -cne 'demo' -or $report.target -ne '8.3' -or
        $report.summary.below_minimum -ne 1 -or $report.summary.unknown -ne 1 -or
        $report.summary.meets_minimum -ne 2) { throw 'Unexpected demo result' }
    'Demo passed'
}
~~~

The validator leaves $LASTEXITCODE at 2 on a successful demo. For CI that forwards the last native exit code, use the Python example above.

デモ成功時も $LASTEXITCODE は 2 です。最後の外部コマンドの終了コードをそのまま返す CI では、上の Python 例を使ってください。

Use full option names. Run `--help` by itself. For a filename starting with a dash, use a relative path such as `./--help`.

オプション名は省略せず、ヘルプは単独で実行します。ハイフンで始まるファイル名には先頭に ./ を付けてください。

Only this demo treats exit 2 as a successful test. For a real upgrade check, preserve the validator's status and keep diagnostics on stderr separate from JSON.

On exit 1, stop the upgrade check. For `cannot read input`, check the file path and permissions. For `cannot decode JSON`, capture a complete export with stderr separate. For `schema mismatch`, compare the export format with [the schema](../docs/report.schema.json). For `cannot load report schema`, restore that file alongside the tool.

## WordPressなしで連携を試す

[上のPython例](#test-an-integration-without-wordpress)は、Python 3.10以上と jsonschema 4.26.0 を使い、展開したフォルダまたはリポジトリのルートで実行します。検証ツールが終了コード2を返し、集計も一致すると、例のプログラムは Demo passed と表示して終了コード0を返します。

実際の診断では検証ツールの終了コードをそのまま扱ってください。0は全件が申告された最低要件を満たす場合、1は入力不正や検証失敗、2は要件不足あり、3は要件不足がなく要件不明ありです。エラー出力はJSONと分けて読み取ります。

終了コード1では更新判定を中断します。`cannot read input` ならファイルの場所と読み取り権限を確認し、`cannot decode JSON` ならエラー出力を分けて再取得します。`schema mismatch` なら出力形式を[スキーマ](../docs/report.schema.json)と照合し、`cannot load report schema` ならスキーマファイルを元の場所に戻します。

## Verify a strict WP-CLI result

Run `python tools/check.py --help` to inspect prerequisites and exit codes without loading WordPress. Run [check.py](check.py) with the absolute path of an authorized WordPress installation and the target PHP version. Activate the plugin first and use a trusted WP-CLI executable. A WordPress bootstrap loads site code.

~~~sh
python tools/check.py /srv/wordpress 8.3
~~~

**POSIX shell CI with `set -e`** — Run this as a script step. Replace the path and target first. The script prints the verified summary before returning the original decision to CI. A missing summary or an unexpected status fails the check with exit 1.

**`set -e` を使う CI** では、下の例をシェルスクリプトのステップとして実行します。パスと更新先を置き換えてください。検証済みの集計を表示してから、判定結果を終了コード 0・2・3 で CI に返します。集計が空の場合や想定外の終了コードは 1 として扱います。

~~~sh
set -e
check_rc=0
summary=$(python tools/check.py /srv/wordpress 8.3) || check_rc=$?
case "$check_rc" in
    0|2|3) test -n "$summary" || exit 1 ;;
    *) exit 1 ;;
esac
printf '%s\n' "$summary"
exit "$check_rc"
~~~

If WP-CLI exits with an unexpected status, the wrapper reports that status on stderr and exits with 1. Treat the result as unavailable even if WP-CLI printed JSON.

On multisite, append `--url=https://example.org/site/` with the authorized site URL. Use an HTTP or HTTPS URL without credentials, query or fragment. Use the literal hostname. Each percent sign in the path must introduce two hexadecimal digits (for example, %20 for a space). Confirm the site separately. The JSON summary omits the URL.

The selected site’s inventory includes WordPress core, active plugins (including network-active plugins), must-use plugins, the active theme and its parent. Inactive plugins and drop-ins are excluded. A plugin with Requires PHP only in readme.txt has an unknown minimum because the check uses the main plugin file’s header. Do not activate plugins to inspect them.

Only a matching result emits the validated summary. Exit 0 covers declared minimums only. Check staging and rollback readiness separately.

## WP-CLIの判定とJSONを照合する

`python tools/check.py --help` で、WordPressを起動せずに必要な環境と終了コードを確認できます。実行権限のある環境で `python tools/check.py /srv/wordpress 8.3` のパスと対象バージョンを置き換えて実行します。信頼できるWP-CLIとプラグインの有効化が必要です。WordPressの起動時にはサイトのコードも実行されます。

WP-CLI が想定外の終了コードを返すと、ツールは元のコードを標準エラーに表示し、1 で終了します。WP-CLI が JSON を出力していても、診断結果は未確認として扱ってください。

マルチサイトでは末尾に `--url=https://example.org/site/` を追加し、利用を許可されたサイトのURLに置き換えます。認証情報、クエリ、フラグメントを含まないHTTPまたはHTTPSのURLを使ってください。ホスト名はそのまま指定し、パス内の % の後には16進数を2桁指定してください（空白なら %20）。集計にはURLが含まれないため、対象サイトは別途確認・記録してください。

対象は選択したサイトの WordPress 本体、有効なプラグイン（ネットワーク有効化を含む）、必須プラグイン、使用中のテーマと親テーマです。無効なプラグインとドロップインは対象外です。プラグインの最低要件はメイン PHP ファイルのヘッダーから読み取るため、readme.txt にしか Requires PHP がない場合は不明になります。診断のためにプラグインを有効化しないでください。

厳格モードの終了コードとJSONの再判定が一致した場合だけ集計を出力します。不一致や検証失敗は終了コード1です。終了コード0でも、本番更新の前に検証環境での動作と復旧手順を確認してください。
