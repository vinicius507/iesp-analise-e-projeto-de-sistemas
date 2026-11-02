from importlib import import_module
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
MODULES = ROOT / "src" / "aegir_hotel" / "modules"


def modules():
    # A folder without Python files is a leftover from another branch, not a module.
    return sorted(
        path.name
        for path in MODULES.iterdir()
        if path.is_dir() and any(path.glob("*.py"))
    )


def test_modules_are_found():
    assert modules()


@pytest.mark.parametrize("module", modules())
def test_module_router_exports_router_and_tags(module):
    router = import_module(f"aegir_hotel.modules.{module}.router")
    assert hasattr(router, "router"), f"{module}/router.py must export `router`."
    assert hasattr(router, "TAGS"), f"{module}/router.py must export `TAGS`."


@pytest.mark.parametrize("module", modules())
def test_module_has_tests_folder(module):
    assert (ROOT / "tests" / module).is_dir(), f"tests/{module}/ is missing."


def test_no_file_is_named_schema():
    found = [
        path.relative_to(ROOT).as_posix()
        for folder in ("src", "tests", "scripts", "migrations")
        for path in (ROOT / folder).rglob("schema.py")
    ]
    assert not found, f"Rename to schemas.py: {found}"


def test_every_adr_is_linked_by_arquitetura():
    arquitetura = (ROOT / "docs" / "ARQUITETURA.md").read_text()
    missing = [
        path.name
        for path in (ROOT / "docs" / "adr").iterdir()
        if f"(adr/{path.name})" not in arquitetura
    ]
    assert not missing, f"Link from docs/ARQUITETURA.md: {missing}"
