import ast
import glob
import os
import re

from translations import TRANSLATIONS, set_language, get_language, t


_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_translations_tr_en_key_parity():
    assert set(TRANSLATIONS["tr"].keys()) == set(TRANSLATIONS["en"].keys())


def test_translations_no_duplicate_keys_in_ast():
    with open(os.path.join(_ROOT, "translations.py"), "r", encoding="utf-8") as f:
        tree = ast.parse(f.read())

    translations_node = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "TRANSLATIONS":
                    translations_node = node.value
                    break

    assert translations_node is not None
    for lang_key_node, lang_dict_node in zip(translations_node.keys, translations_node.values):
        lang = lang_key_node.value
        seen = set()
        duplicates = []
        for k_node in lang_dict_node.keys:
            key = k_node.value
            if key in seen:
                duplicates.append(key)
            seen.add(key)
        assert not duplicates, f"Duplicate keys in TRANSLATIONS['{lang}']: {duplicates}"


def test_all_code_translation_keys_exist():
    tr_keys = set(TRANSLATIONS["tr"].keys())
    en_keys = set(TRANSLATIONS["en"].keys())
    missing = []

    for path in glob.glob(os.path.join(_ROOT, "**", "*.py"), recursive=True):
        rel = os.path.relpath(path, _ROOT)
        if rel.startswith("tests" + os.sep) or rel.startswith(".agents" + os.sep) or ".venv" in rel:
            continue
        with open(path, "r", encoding="utf-8") as f:
            src = f.read()
        for match in re.finditer(r'\bt\(\s*["\']([A-Za-z0-9_]+)["\']', src):
            key = match.group(1)
            if key not in tr_keys or key not in en_keys:
                missing.append((rel, key))

    assert not missing, f"Missing translation keys: {missing}"


def test_gas_composition_warning_body_formats_in_both_languages():
    orig_lang = get_language()
    try:
        for lang in ("tr", "en"):
            set_language(lang)
            formatted = t("gas_composition_warning_body").format(total=95.0, sign="-", diff=-5.0)
            assert "95.00" in formatted
            assert "-5.00" in formatted
    finally:
        set_language(orig_lang)
