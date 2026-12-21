"""Exercise the release demo and dashboard script in an offline browser."""
import json
import shutil
import sys
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from validate_report import validate


def download(page, label):
    with page.expect_download() as pending:
        page.get_by_role("button", name=label, exact=True).click()
    return json.loads(pending.value.path().read_bytes())


def main():
    sample = json.loads((ROOT / "docs/example.json").read_bytes())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("google-chrome"))
        context = browser.new_context(offline=True, viewport={"width": 375, "height": 800})
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto((ROOT / "dist/preflight-demo.html").as_uri())
        assert page.locator("html").get_attribute("lang") == "en"
        assert download(page, "Export JSON") == sample
        assert set(download(page, "Save baseline")) == {"php", "date", "extensions"}
        page.get_by_role("button", name="Try a sample layout change").click()
        page.wait_for_selector(".difference canvas")
        page.get_by_role("button", name="日本語").click()
        page.wait_for_selector(".difference canvas")
        assert page.evaluate("document.documentElement.scrollWidth") <= 375
        assert page.locator("html").get_attribute("lang") == "ja"
        assert "更新" in page.title()
        assert download(page, "診断JSONを保存") == sample
        page.locator(".actions label input").fill("8.x")
        assert page.get_by_role("button", name="診断JSONを保存").is_disabled()

        # Supply synthetic WordPress data to the actual packaged dashboard script.
        page.goto("about:blank")
        page.set_content('<div id="wppf"></div>')
        page.evaluate("data => { window.wppfSnapshot = data; }", {
            "items": sample["items"], "php": "8.1.0", "locale": "en_US",
            "date": "2026-01-01 UTC", "extensions": ["fixture_extension"],
        })
        with ZipFile(ROOT / "dist/wp-php-preflight.zip") as package:
            page.add_style_tag(content=package.read("wp-php-preflight/assets/style.css").decode())
            page.add_script_tag(content=package.read("wp-php-preflight/assets/app.js").decode())
        baseline = download(page, "Save baseline")
        assert baseline["extensions"] == ["fixture_extension"]
        previous = {**baseline, "php": "7.4.33", "extensions": ["Fixture_Extension", "imagick"]}
        picker = page.locator(".actions input[type=file]")
        picker.set_input_files({"name": "previous.json", "mimeType": "application/json",
                                "buffer": json.dumps(previous).encode()})
        missing = page.get_by_text("Missing extensions — imagick", exact=True)
        missing.wait_for(timeout=5000)
        assert page.get_by_text("PHP 7.4.33 → 8.1.0").is_visible()
        # A diagnostic report is not a server baseline. Keep the prior comparison.
        with page.expect_event("dialog", timeout=5000) as warning:
            page.once("dialog", lambda dialog: dialog.dismiss())
            picker.set_input_files({"name": "report.json", "mimeType": "application/json",
                                    "buffer": json.dumps(sample).encode()})
        assert "Invalid baseline" in warning.value.message
        assert missing.is_visible()
        assert download(page, "Save baseline") == baseline
        assert page.locator("#wppf").get_attribute("lang") == "en"
        assert page.locator("html").get_attribute("lang") is None
        page.locator("textarea").first.fill("PHP Warning: example private message")
        for target, expected in [("8.3", 2), ("8.4", 3)]:
            page.locator(".actions label input").fill(target)
            result = download(page, "Export JSON")
            assert validate(result, target, "web") == expected
            assert "private message" not in json.dumps(result)
        page.emulate_media(media="print")
        assert not page.locator("textarea").first.is_visible()
        assert not errors, errors
        browser.close()
    print("Offline demo, bilingual UI, packaged web reports and print checks passed")


if __name__ == "__main__":
    main()
