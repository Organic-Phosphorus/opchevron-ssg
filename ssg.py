import shutil
import tomllib
from pathlib import Path

import chevron

ROOT = Path(__file__).resolve().parent
GLOBAL_FILE = ROOT / "global.toml"
CONTENT_DIR = ROOT / "content"
TEMPLATES_DIR = ROOT / "templates"
STATIC_DIR = ROOT / "static"
OUTPUT_DIR = ROOT / "output"
DEFAULT_TEMPLATE = "base.mustache"
TEMPLATE_EXTENSIONS = (".html", ".mustache")


def load_toml(path: Path) -> dict:
    with path.open("rb") as f:
        return tomllib.load(f)


def deep_merge(base: dict, override: dict) -> dict:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_partials(templates_dir: Path) -> dict[str, str]:
    partials: dict[str, str] = {}
    if not templates_dir.exists():
        return partials
    for file_path in templates_dir.iterdir():
        if file_path.is_file() and file_path.suffix in TEMPLATE_EXTENSIONS:
            content = file_path.read_text(encoding="utf-8")
            partials[file_path.stem] = content
            partials[file_path.name] = content
    return partials


def copy_static(static_dir: Path, output_dir: Path) -> None:
    target = output_dir / "static"
    if target.exists():
        shutil.rmtree(target)
    if static_dir.exists():
        shutil.copytree(static_dir, target)


def build_site() -> None:
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    global_data = load_toml(GLOBAL_FILE) if GLOBAL_FILE.exists() else {}
    partials = load_partials(TEMPLATES_DIR)

    if not CONTENT_DIR.exists():
        copy_static(STATIC_DIR, OUTPUT_DIR)
        return

    for toml_path in sorted(CONTENT_DIR.rglob("*.toml")):
        page_data = load_toml(toml_path)
        template_name = page_data.get("template", DEFAULT_TEMPLATE)
        template_path = TEMPLATES_DIR / template_name

        if not template_path.exists():
            raise FileNotFoundError(
                f"Template '{template_name}' not found for '{toml_path}'."
            )

        template_str = template_path.read_text(encoding="utf-8")
        context = deep_merge(global_data, page_data)
        rendered_html = chevron.render(
            template=template_str,
            data=context,
            partials_dict=partials,
        )

        rel_path = toml_path.relative_to(CONTENT_DIR)
        out_path = (OUTPUT_DIR / rel_path).with_suffix(".html")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered_html, encoding="utf-8")

    copy_static(STATIC_DIR, OUTPUT_DIR)


if __name__ == "__main__":
    build_site()