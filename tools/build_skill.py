"""Build the portable agent skill separately from the WordPress upload."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = ("SKILL.md", "agents/openai.yaml", "tools/check.py", "tools/self_test.py", "tools/validate_report.py",
         "docs/example.json", "docs/report.schema.json", "LICENSE")


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / "wp-php-preflight-skill.zip"
    with ZipFile(archive, "w") as package:
        for name in FILES:
            base = ROOT / "skills/wp-php-preflight" if name in ("SKILL.md", "agents/openai.yaml") else ROOT
            entry = ZipInfo("wp-php-preflight/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, (base / name).read_bytes().replace(b"\r\n", b"\n"), compress_type=ZIP_DEFLATED)
    return archive


if __name__ == "__main__":
    print(build(ROOT / "dist"))
