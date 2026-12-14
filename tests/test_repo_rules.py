"""Rules CLAUDE.md used to state in prose, now checked instead.

Each one was a sentence an agent had to read and remember; a failing test
says the same thing at the moment it matters, and cannot drift from the code.
"""

import ast
import json
import pathlib
import re
import subprocess
import sys

from _harness import TRANSLATIONS
import pytest
from test_snapshot import MODEL_ID_RANGE

from custom_components.cozytouch.magellan.capability_table import (
    CAPABILITIES,
    CapabilityType,
)
from custom_components.cozytouch.magellan.model_catalogue import MODEL_CATALOGUE

ROOT = pathlib.Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "custom_components" / "cozytouch"


def entity_key_order(path):
    with open(path, encoding="utf-8") as handle:
        entity = json.load(handle)["entity"]
    return {platform: list(keys) for platform, keys in entity.items()}


@pytest.mark.parametrize("path", TRANSLATIONS[1:])
def test_every_language_lists_its_names_in_the_order_of_strings_json(path):
    """A name goes in at the same place in every file, so the six diff alike."""
    assert entity_key_order(path) == entity_key_order(TRANSLATIONS[0])


@pytest.mark.parametrize("path", sorted(ROOT.glob("requirements_*.txt")))
def test_requirements_are_pinned_exactly(path):
    """`>=` resolves to whatever is newest the day CI runs ; a `<` cap stays."""
    loose = [
        line
        for line in path.read_text().splitlines()
        if line.strip() and not line.startswith("#") and not re.search("==|<", line)
    ]
    assert not loose


def test_ci_tests_the_home_assistant_each_requirements_file_pins():
    workflow = (ROOT / ".github" / "workflows" / "tests.yaml").read_text()
    matrix = dict(
        re.findall(r'homeassistant: "([^"]+)"\s+requirements: "([^"]+)"', workflow)
    )
    pinned = {
        re.search(r"^homeassistant==(\S+)", (ROOT / name).read_text(), re.M)[1]: name
        for name in ("requirements_test.txt", "requirements_test_min.txt")
    }
    assert {v: k for k, v in matrix.items()} == {v: k for k, v in pinned.items()}


def test_the_snapshot_walks_every_catalogued_model():
    """A model id above the range is mapped by nothing the tests look at."""
    assert max(MODEL_CATALOGUE) in MODEL_ID_RANGE


def test_the_readme_contact_address_is_the_public_alias():
    assert "<midtown_saucers9e@icloud.com>" in (ROOT / "README.md").read_text()


# The families' fixtures are dumps too ; their manifest, a list, is not.
DUMPS = sorted(
    path
    for path in ROOT.glob("scripts/test_ha/**/*.json")
    if path.name != "families.json"
)

# Typed from the capture corpus, which is not committed ; see docs/decisions.md.
TYPED_BEFORE_ANY_DUMP = frozenset({
    6, 9, 11, 16, 18, 19, 20, 23, 24, 25, 26, 27, 28, 29, 39, 41, 42, 43, 44, 45,
    46, 48, 49, 50, 57, 58, 59, 60, 61, 62, 63, 72, 75, 76, 78, 81, 82, 83, 86, 89,
    90, 92, 96, 97, 100, 106, 107, 109, 110, 111, 112, 113, 114, 116, 118, 119, 169,
    178, 182, 183, 186, 187, 192, 193, 194, 195, 226, 227, 228, 231, 233, 237, 238,
    239, 240, 241, 242, 243, 245, 246, 247, 248, 249, 250, 251, 254, 256, 264, 265,
    266, 267, 269, 280, 283, 285, 286, 287, 290, 292, 293, 298, 300, 301, 302, 304,
    307, 309, 313, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 328, 331,
    332, 333, 334, 342, 343, 345, 346, 349, 360, 361, 362, 370, 371, 380, 58773,
    100102, 100103, 100306, 100320, 100321, 100322, 100323, 100324, 100325, 100326,
    100327, 100328, 100329, 100330, 100331, 100332, 100333, 100400, 100402, 100406,
    100409, 100505, 100506, 100607, 100802, 100804, 101302, 103114, 103115, 103116,
    103118, 103119, 103199, 103626, 103627, 104025, 104044, 104047, 104050, 104051,
    105300, 105301, 105304, 105906, 105907, 106000, 107451, 107452, 107453, 207451,
})


def test_a_capability_is_typed_only_once_a_dump_reports_it():
    seen = {
        int(capabilityId)
        for path in DUMPS
        for device in json.loads(path.read_text()).get("data", {}).get("devices", [])
        for capabilityId in device.get("capabilities", {}).get("values", {})
    }
    typed = {
        i for i, row in CAPABILITIES.items() if row.type is not CapabilityType.STRING
    }

    new = sorted(typed - seen - TYPED_BEFORE_ANY_DUMP)
    assert not new, (
        f"{new} typed with no committed dump reporting them. An id no device has "
        "confirmed is type=STRING, category=DIAG, enabled_by_default=False, "
        "no bits, no reads_as -- whatever the catalogue's type and unit say. "
        "Commit the dump that shows the value (scripts/test_ha/) to claim a type."
    )


def _names_a_model_id(node):
    if isinstance(node, ast.Name | ast.Attribute):
        return getattr(node, "id", getattr(node, "attr", "")) == "modelId"
    return isinstance(node, ast.Subscript) and getattr(node.slice, "value", None) == (
        "modelId"
    )


def _int_literals(node):
    if isinstance(node, ast.Constant):
        return isinstance(node.value, int) and not isinstance(node.value, bool)
    if isinstance(node, ast.Tuple | ast.List | ast.Set):
        return bool(node.elts) and all(_int_literals(elt) for elt in node.elts)
    return False


@pytest.mark.parametrize(
    "path",
    sorted(p for p in PACKAGE.rglob("*.py") if not p.name.startswith("model")),
    ids=lambda p: str(p.relative_to(PACKAGE)),
)
def test_no_behaviour_is_keyed_on_a_model_id_outside_model_py(path):
    """A device is typed from its productId, its parent's productId or its
    modelFamily, in model.py ; `if modelId == 1505` anywhere else fixes one
    household and leaves the rest of the family wrong.
    """
    keyed = [
        f"{path.name}:{node.lineno}"
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Compare)
        and any(map(_names_a_model_id, [node.left, *node.comparators]))
        and any(map(_int_literals, [node.left, *node.comparators]))
    ]
    assert not keyed


# A mask's members are written once. See docs/decisions.md (#288).


def _int_flags(tree):
    """The `IntFlag` classes a module defines, as name -> {value: member}."""
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and any(
            getattr(base, "id", getattr(base, "attr", None)) == "IntFlag"
            for base in node.bases
        ):
            found[node.name] = {
                stmt.value.value: stmt.targets[0].id
                for stmt in node.body
                if isinstance(stmt, ast.Assign)
                and isinstance(stmt.value, ast.Constant)
                and isinstance(stmt.value.value, int)
            }
    return found


SOURCES = {
    path: ast.parse(path.read_text(encoding="utf-8"))
    for path in sorted(PACKAGE.rglob("*.py"))
}
INT_FLAGS = [
    (path, name, members)
    for path, tree in SOURCES.items()
    for name, members in _int_flags(tree).items()
]


def test_a_mask_is_one_enum_in_one_module():
    names = [name for _, name, _ in INT_FLAGS]
    assert len(names) == len(set(names))

    members = [tuple(sorted(found.items())) for _, _, found in INT_FLAGS]
    assert len(members) == len(set(members)), "two enums list the same members"


def _labelled_bits(node):
    """A literal tuple of (integer, label) pairs as a dict, None otherwise."""
    if not isinstance(node, ast.Tuple) or not node.elts:
        return None
    pairs = {}
    for pair in node.elts:
        if not (
            isinstance(pair, ast.Tuple)
            and len(pair.elts) == 2
            and all(isinstance(part, ast.Constant) for part in pair.elts)
            and isinstance(pair.elts[0].value, int)
            and isinstance(pair.elts[1].value, str)
        ):
            return None
        pairs[pair.elts[0].value] = pair.elts[1].value
    return pairs


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: str(p.relative_to(PACKAGE)))
def test_a_mask_that_has_an_enum_is_not_listed_again(path):
    """A literal tuple of bits beside an enum of the same bits is the second
    list : `bits_of` the enum instead.

    Matched on the labels as well : two masks can use the same four bits,
    as `dhw_panel_capabilities` (336) and the heating ranges (105012) do.
    """
    enums = {
        frozenset((value, label.lower()) for value, label in members.items()): name
        for _, name, members in INT_FLAGS
        if len(members) > 1
    }
    again = [
        f"line {node.lineno} lists {enums[frozenset(bits.items())]} again"
        for node in ast.walk(SOURCES[path])
        if (bits := _labelled_bits(node)) and frozenset(bits.items()) in enums
    ]
    assert again == []


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: str(p.relative_to(PACKAGE)))
def test_no_bit_is_read_as_a_bare_integer(path):
    bare = [
        f"line {node.lineno}: {ast.unparse(node)}"
        for node in ast.walk(SOURCES[path])
        if isinstance(node, ast.BinOp)
        and isinstance(node.op, ast.BitAnd)
        and any(
            isinstance(side, ast.Constant) and isinstance(side.value, int)
            for side in (node.left, node.right)
        )
    ]
    assert bare == []


def _imports(path):
    """The modules a file imports from this package, as dotted names from
    its root : `overkiz.dump`, `model`.
    """
    here = path.relative_to(PACKAGE).parent.parts
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.level:
            base = here[: len(here) - (node.level - 1)]
            module = node.module.split(".") if node.module else []
            for alias in node.names if not module else [None]:
                yield ".".join([*base, *module, *([alias.name] if alias else [])])


# What each folder may import of the package, besides itself.
MAY_IMPORT = {"account": (), "magellan": ("account",), "overkiz": ("account",)}


@pytest.mark.parametrize(
    "path", sorted(PACKAGE.rglob("*.py")), ids=lambda p: str(p.relative_to(PACKAGE))
)
def test_the_two_protocols_keep_to_their_own_folders(path):
    """A module under `magellan/` or `overkiz/` imports its own folder and
    `account/`, which imports neither ; only the root, which Home Assistant
    loads, names both protocols. So a change to one cannot break the other.
    """
    home = path.relative_to(PACKAGE).parts[0]
    if home not in MAY_IMPORT:
        return
    assert not [
        module
        for module in _imports(path)
        if module.split(".")[0] not in (home, *MAY_IMPORT[home])
    ]


@pytest.mark.parametrize(
    "path", sorted(PACKAGE.rglob("*.py")), ids=lambda p: str(p.relative_to(PACKAGE))
)
def test_a_protocol_never_imports_its_own_entities(path):
    """Under each folder, `entities/` is what shows in Home Assistant and
    the rest is the protocol. The entities read the protocol, never the
    reverse : what a device is or takes cannot come to depend on how it is
    drawn. A protocol may still build on the account's entities.
    """
    parts = path.relative_to(PACKAGE).parts
    if parts[0] not in MAY_IMPORT or parts[1] == "entities":
        return
    assert not [
        module
        for module in _imports(path)
        if module.split(".")[:2] == [parts[0], "entities"]
    ]


def test_a_platform_file_is_under_entities():
    """A module that defines an entity class sits in `entities/`, so the
    folder's list says what is Home Assistant's and what is Atlantic's.
    """
    strays = [
        str(path.relative_to(PACKAGE))
        for half in MAY_IMPORT
        for path in sorted((PACKAGE / half).glob("*.py"))
        if any(
            isinstance(node, ast.ClassDef)
            and any(ast.unparse(base).endswith("Entity") for base in node.bases)
            for node in ast.walk(ast.parse(path.read_text()))
        )
    ]
    assert strays == []


@pytest.mark.parametrize(
    ("message", "ok"),
    [
        ("Stop offering an eco mode", True),
        ("fix(ac): eco mode", False),
        ("Name the flags (#199)", True),
        ("Added the flags", False),
        ("Name the flags\n" + "x" * 77, False),
        ("Name the flags\nCo-Authored-By: " + "x" * 80, True),
    ],
)
def test_gitlint_holds_the_commit_style(message, ok, tmp_path):
    """.gitlint, as scripts/check.sh and CI run it."""
    gitlint = pathlib.Path(sys.executable).with_name("gitlint")
    if not gitlint.exists():
        pytest.skip("gitlint comes with requirements_lint.txt")
    subject, _, extra = message.partition("\n")
    body = "The rooms read 100004 = 1 and the app shows no eco tile.\n" + extra
    (tmp_path / "msg").write_text(f"{subject}\n\n{body}\n")
    run = subprocess.run(  # noqa: S603 -- the venv's own gitlint, fixed arguments
        [gitlint, "--config", ROOT / ".gitlint", "--msg-filename", tmp_path / "msg"],
        capture_output=True,
        check=False,
    )
    assert (run.returncode == 0) is ok, run.stderr
