"""The catalogue of Overkiz commands : every name sent, in one typed place.

Pins that a command's name is written in `overkiz/commands.py` and nowhere
else in the package, that every name there says which device takes it, with
which parameters and how we know, and that the names built from a side
(heating, cooling) all exist. It says the catalogue is complete, not that a
device takes any of it.
"""

import ast
from pathlib import Path
import re

import pytest

from custom_components.cozytouch_cloud.overkiz import writes
from custom_components.cozytouch_cloud.overkiz.commands import (
    COMMANDS,
    Command,
    Source,
    Target,
)

PACKAGE = (
    Path(__file__).parents[1] / "custom_components" / "cozytouch_cloud" / "overkiz"
)
NAME = re.compile(r"^(set|refresh|cancel)[A-Z]\w+$")
MODULES = sorted(p for p in PACKAGE.glob("*.py") if p.name != "commands.py")


def test_every_command_says_where_it_goes_and_how_it_is_known():
    assert set(COMMANDS) == set(Command)
    for spec in COMMANDS.values():
        assert isinstance(spec.target, Target)
        assert isinstance(spec.source, Source)
        assert all(isinstance(kind, type) for kind in spec.parameters)


def test_a_refresh_the_device_declares_takes_no_parameter():
    for command, spec in COMMANDS.items():
        if spec.source is Source.DECLARED:
            assert command.startswith("refresh")
            assert spec.parameters == ()


@pytest.mark.parametrize("path", MODULES, ids=lambda p: p.name)
def test_no_module_writes_a_commands_name_itself(path):
    tree = ast.parse(path.read_text())
    wrapped = {
        id(call.args[0])
        for call in ast.walk(tree)
        if isinstance(call, ast.Call)
        and isinstance(call.func, ast.Name)
        and call.func.id == "Command"
        and call.args
    }

    pieces = {
        id(piece)
        for node in ast.walk(tree)
        if isinstance(node, ast.JoinedStr)
        for piece in node.values
    }

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in pieces
        ):
            assert not NAME.match(node.value), f"{path.name}: {node.value}"
        if isinstance(node, ast.JoinedStr) and id(node) not in wrapped:
            head = node.values[0]
            literal = head.value if isinstance(head, ast.Constant) else ""
            assert not re.match(r"(set|refresh)[A-Z{]", str(literal)), path.name


@pytest.mark.parametrize("side", [writes.HEATING, writes.COOLING])
def test_every_name_built_from_a_side_is_in_the_catalogue(side):
    for name in (
        f"set{side}OnOffState",
        f"setPassAPC{side}Mode",
        f"set{side}TargetTemperature",
        f"setComfort{side}TargetTemperature",
        f"setEco{side}TargetTemperature",
        f"setActive{side}TimeProgram",
        f"refreshPassAPC{side}Mode",
        f"refreshPassAPC{side}Profile",
        f"refreshZonesPassAPC{side}Profile",
    ):
        assert Command(name) in COMMANDS


def test_a_command_is_its_name_on_the_wire():
    assert Command.SET_TIME_PROGRAM_BY_ID == "setTimeProgramById"
    assert f"{Command.CANCEL_ABSENCE}" == "cancelAbsence"
