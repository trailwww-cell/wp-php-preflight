"""Build a WordPress upload and the standalone demo using only Python 3.9+."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "wp-php-preflight.php", "report.php", "assets/style.css", "assets/app.js",
    "LICENSE", "README.md", "docs/ja.md", "docs/agents.md", "docs/example.json",
    "docs/report.schema.json", "docs/demo.html", "docs/report.png", "docs/diff.png",
)


def content(name):
    data = (ROOT / name).read_bytes()
    return data if name.endswith(".png") else data.replace(b"\r\n", b"\n")


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    page = content("docs/demo.html")
    for reference, tag, asset in (
        (b'<link rel="stylesheet" href="../assets/style.css">', b"style", "assets/style.css"),
        (b'<script src="../assets/app.js"></script>', b"script", "assets/app.js"),
    ):
        if page.count(reference) != 1:
            raise ValueError("Missing or duplicate demo reference to " + asset)
        page = page.replace(reference, b"<%s>%s</%s>" % (tag, content(asset), tag))
    (destination / "preflight-demo.html").write_bytes(page)

    archive = destination / "wp-php-preflight.zip"
    with ZipFile(archive, "w") as package:
        for name in FILES:
            entry = ZipInfo("wp-php-preflight/" + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, content(name), compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as package:
        for name in FILES:
            if package.read("wp-php-preflight/" + name) != content(name):
                raise ValueError("Package mismatch for " + name)


if __name__ == "__main__":
    build(ROOT / "dist")
