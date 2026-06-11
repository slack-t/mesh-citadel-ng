import re
from pathlib import Path

from citadel.i18n.translator import Translator


def _flatten(d, prefix=""):
    """Yield all dot-notation leaf keys from a nested dict."""
    for k, v in d.items():
        full = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            if "one" in v or "other" in v:
                yield full
            else:
                yield from _flatten(v, full)
        else:
            yield full


def test_catalog_key_sets_are_identical():
    t = Translator()
    en_keys = set(_flatten(t.catalogs["en"]))
    de_keys = set(_flatten(t.catalogs["de"]))
    missing_in_de = en_keys - de_keys
    missing_in_en = de_keys - en_keys

    assert not missing_in_de, f"Keys in en.yaml but not de.yaml: {missing_in_de}"
    assert not missing_in_en, f"Keys in de.yaml but not en.yaml: {missing_in_en}"


def test_plural_nodes_have_both_forms():
    t = Translator()

    for locale, catalog in t.catalogs.items():

        def check(d, path=""):
            for k, v in d.items():
                full = f"{path}.{k}" if path else k
                if isinstance(v, dict):
                    if "one" in v or "other" in v:
                        assert "one" in v, f"{locale}/{full} missing 'one'"
                        assert "other" in v, f"{locale}/{full} missing 'other'"
                    else:
                        check(v, full)

        check(catalog)


def _catalog_has_key(catalog: dict, key: str) -> bool:
    """Return True when a dot-notation key exists in the catalog."""
    node = catalog
    for part in key.split("."):
        if not isinstance(node, dict):
            return False
        node = node.get(part)
        if node is None:
            return False
    return True


def test_all_used_keys_exist_in_en_catalog():
    """Every literal t() key referenced in citadel/ must exist in en.yaml."""
    catalog = Translator().catalogs["en"]
    pattern = re.compile(
        r'(?:context\.t|context\.tn|\bt|\btn)\s*\(\s*["\']([a-z][a-z0-9_.]+[a-z0-9])["\']'
    )
    citadel_root = Path(__file__).parent.parent / "citadel"
    missing = []

    for py_file in sorted(citadel_root.rglob("*.py")):
        if "__pycache__" in str(py_file):
            continue
        text = py_file.read_text(encoding="utf-8")
        for match in pattern.finditer(text):
            key = match.group(1)
            if not _catalog_has_key(catalog, key):
                missing.append(f"{py_file.relative_to(citadel_root.parent)} -> {key}")

    assert not missing, (
        "Keys used in code but missing from en.yaml:\n" + "\n".join(missing)
    )
