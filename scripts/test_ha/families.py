r"""Photograph every device family before and after a change, and compare.

A family is a diagnostics dump that stands for one kind of installation --
the maintainer's Navizone, a reporter's Takao rooms, radiators behind a hub,
a water heater -- listed in `families/families.json`. For each one this
starts two throwaway Home Assistants against the fake cloud, one with the
integration as it is on the base branch and one with the working tree's,
and takes the same series from both : every device page, the dialog of every
climate and water heater entity, and every entity's state.

    python scripts/test_ha/families.py list
    python scripts/test_ha/families.py compare [--base REF] [--out DIR] \
        [--family NAME]... [--jobs N] [--check]
    python scripts/test_ha/families.py upload --pr N [--out DIR]

`compare` writes into DIR (default `.test-ha-families`, wiped first) :

    report.md                   the verdict, family by family
    <family>/sheet-<n>.png      every page of the family after the change
    <family>/changed/<page>.png a page that moved : before left, after right
    <family>/states.diff        the entities that appeared, left or changed
    <family>/{before,after}/    the series themselves

It exits 0 whatever it finds -- a change that is meant to show is not a
failure -- unless `--check` is given, which is for a change that must show
nowhere. `upload` puts the sheets and the changed pages on a pull request
through uploads.sh, as `.claude/skills/family-shots` describes.

REF defaults to the merge base with `origin/main`. Both sides run the
working tree's fake cloud and fixtures : the instrument is the same, only
the integration differs. Needs Pillow, which the Home Assistant venv has :
run it with `.venv-ha/bin/python` where the system Python lacks it.
"""

import argparse
import concurrent.futures
import difflib
import io
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
MANIFEST = HERE / "families" / "families.json"
DEFAULT_OUT = ROOT / ".test-ha-families"
REPOSITORY = "mathieuletyrant/cozytouch-hacs"
SIDES = ("before", "after")

# Entities whose dialog is worth a picture of its own : the device page
# shows the others whole.
DIALOG_DOMAINS = ("climate", "water_heater")

# What a state carries that says when it was read, not what was read.
VOLATILE_ATTRIBUTES = {"last_changed", "last_updated", "last_reported", "context"}

DEVICES_TEMPLATE = """
{%- set ns = namespace(devices=[]) -%}
{%- for entity in integration_entities('cozytouch') -%}
  {%- set device = device_id(entity) -%}
  {%- if device and device not in ns.devices -%}
    {%- set ns.devices = ns.devices + [device] -%}
  {%- endif -%}
{%- endfor -%}
[{%- for device in ns.devices -%}
  {{ {"id": device, "name": device_attr(device, "name"),
      "model": device_attr(device, "model"),
      "child": device_attr(device, "via_device_id") is not none,
      "entities": device_entities(device)} | tojson }}
  {%- if not loop.last %},{% endif -%}
{%- endfor -%}]
"""


def families(names: list[str] | None = None) -> list[dict]:
    known = json.loads(MANIFEST.read_text())
    for family in known:
        family["dump"] = str((MANIFEST.parent / family["dump"]).resolve())
    if not names:
        return known
    unknown = set(names) - {family["name"] for family in known}
    if unknown:
        raise SystemExit(f"No such family : {', '.join(sorted(unknown))}")
    return [family for family in known if family["name"] in names]


def git(*args: str) -> bytes:
    # S603, S607: fixed git commands on this repository.
    return subprocess.run(  # noqa: S603
        ["git", "-C", str(ROOT), *args],  # noqa: S607
        check=True,
        capture_output=True,
    ).stdout


def base_integration(ref: str | None, work: pathlib.Path) -> tuple[str, pathlib.Path]:
    """The integration as REF has it, unpacked, and the commit that is."""
    if ref is None:
        # A stale `origin/main` gives a merge base older than the branch's
        # real one, and a "before" that is not what the pull request has.
        try:
            git("fetch", "--quiet", "origin", "main")
        except subprocess.CalledProcessError:
            print("origin/main not fetched ; comparing with the local copy")
        ref = git("merge-base", "HEAD", "origin/main").decode().strip()
    commit = git("rev-parse", "--short", ref).decode().strip()
    archive = git("archive", ref, "custom_components/cozytouch")
    target = work / "base"
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(target, filter="data")
    return commit, target / "custom_components" / "cozytouch"


def free(port: int) -> bool:
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", port)) != 0


class Instance:
    """One Home Assistant of one side of one family, driven through run.py."""

    def __init__(
        self,
        family: dict,
        side: str,
        source: pathlib.Path,
        rank: int,
        work: pathlib.Path,
    ) -> None:
        self.family, self.side = family, side
        self.dir = work / f"{family['name']}-{side}"
        base = int(os.environ.get("FAMILIES_PORT_BASE", "8200"))
        self.port, fake = base + rank, base + 500 + rank
        for port in (self.port, fake):
            if not free(port):
                raise SystemExit(
                    f"Port {port} is taken ; set FAMILIES_PORT_BASE to a free range"
                )
        self.env = {
            **os.environ,
            "TEST_HA_DIR": str(self.dir),
            "TEST_HA_PORT": str(self.port),
            "TEST_FAKE_PORT": str(fake),
            "TEST_HA_SOURCE": str(source),
        }
        self.env.setdefault("NODE_PATH", node_path())

    def run(self, *args: str) -> str:
        # S603: this interpreter, this repository's driver.
        done = subprocess.run(  # noqa: S603
            [sys.executable, str(HERE / "run.py"), *args],
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode:
            raise RuntimeError(
                f"run.py {args[0]} failed : "
                + (done.stderr or done.stdout).strip()[-600:]
            )
        return done.stdout

    def api(self, path: str, body: dict | None = None) -> object:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read().decode()
        try:
            return json.loads(raw)
        except ValueError:
            return raw

    def devices(self) -> list[dict]:
        return self.api("/api/template", {"template": DEVICES_TEMPLATE})

    def settle(self) -> list[dict]:
        """The devices, once the first poll after setup has been and gone.

        Some entities only take their state at that poll, a minute after
        setup, so a series taken sooner differs from one taken later. The
        poll is seen in a timestamp sensor moving ; an account with none is
        given the time a poll takes.
        """
        first, seen, deadline = None, None, time.time() + 90
        while True:
            devices = self.devices()
            states = {state["entity_id"]: state for state in self.api("/api/states")}
            clocks = {
                entity: state["state"]
                for entity, state in states.items()
                if state["attributes"].get("device_class") == "timestamp"
                and any(entity in device["entities"] for device in devices)
                and recent(state["state"])
            }
            first = first if first is not None else clocks
            polled = clocks != first or time.time() > deadline
            still = {entity: steady(state) for entity, state in states.items()}
            if devices and polled and (devices, still) == seen:
                self.states = states
                return devices
            seen = (devices, still)
            time.sleep(3)

    def series(self, out: pathlib.Path) -> None:
        """Start, take every page and every state into OUT, stop."""
        out.mkdir(parents=True)
        try:
            self.run("start", self.family["dump"])
            self.token = self.run("token").strip()
            devices = self.settle()
            version = self.api("/api/config")["version"]
            states = self.states

            # The gateway first, then by name ; a second device of the same
            # name is told apart by its entities, which do not depend on
            # the order Home Assistant registered them in.
            devices.sort(key=lambda d: (d["child"], d["name"], sorted(d["entities"])))
            plan, snapshot, taken = [], {}, set()
            for device in devices:
                page = slug(device["name"])
                while page in taken:
                    page += "-bis"
                taken.add(page)
                path = f"/config/devices/device/{device['id']}"
                plan.append(
                    {
                        "path": path,
                        "out": str(out / f"{page}.png"),
                        "whole": True,
                        "steady": True,
                    }
                )
                entities = sorted(device["entities"])
                plan.extend(
                    {
                        "path": f"{path}?more-info-entity-id={entity}",
                        "out": str(out / f"{page}--{slug(entity)}.png"),
                        "steady": True,
                    }
                    for entity in entities
                    if entity.split(".")[0] in DIALOG_DOMAINS and entity in states
                )
                snapshot[f"{page} ({device['model']})"] = {
                    entity: steady(states.get(entity)) for entity in entities
                }

            (out / "plan.json").write_text(json.dumps(plan))
            (out / "states.json").write_text(
                json.dumps(snapshot, indent=1, ensure_ascii=False, sort_keys=True)
            )
            (out / "version").write_text(version)
            # S603: node from the PATH, this repository's script.
            subprocess.run(  # noqa: S603
                [
                    shutil.which("node") or "node",
                    str(HERE / "screenshot.cjs"),
                    "--batch",
                    str(out / "plan.json"),
                ],
                env=self.env,
                check=True,
                capture_output=True,
                text=True,
            )
        finally:
            self.run("stop")


def node_path() -> str:
    try:
        # S603: a fixed npm command.
        return subprocess.run(  # noqa: S603
            [shutil.which("npm") or "npm", "root", "-g"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def steady(state: dict | None) -> object:
    """What an entity shows, without when it was read."""
    if state is None:
        return "not created (disabled, or never set up)"
    value = state["state"]
    attributes = {
        key: item
        for key, item in state["attributes"].items()
        if key not in VOLATILE_ATTRIBUTES
    }
    if attributes.get("device_class") == "timestamp" and recent(value):
        value = "<now>"
    return {"state": value, **{f"@{key}": item for key, item in attributes.items()}}


def recent(value: str) -> bool:
    """Whether a timestamp state is this run's own clock : within the hour."""
    try:
        then = time.mktime(time.strptime(value[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        return False
    return abs(time.mktime(time.gmtime()) - then) < 3600


def compare_images(family: pathlib.Path) -> tuple[list[str], list[str]]:
    """The pages that differ, composed side by side ; and the after sheet."""
    from PIL import Image, ImageChops, ImageDraw

    before = {p.name: p for p in (family / "before").glob("*.png")}
    after = {p.name: p for p in (family / "after").glob("*.png")}
    changed = []
    for name in sorted(before.keys() | after.keys()):
        sides = [
            Image.open(side[name]).convert("RGB") if name in side else None
            for side in (before, after)
        ]
        box = None
        if None in sides:
            present = next(image for image in sides if image is not None)
            sides = [
                image or Image.new("RGB", present.size, "#dddddd") for image in sides
            ]
            box = (0, 0, *present.size)
        elif sides[0].size != sides[1].size:
            box = (
                0,
                0,
                *(max(pair) for pair in zip(sides[0].size, sides[1].size, strict=True)),
            )
        else:
            box = ImageChops.difference(*sides).getbbox()
        if box is None:
            continue
        changed.append(name)
        bottom = max(trimmed(image).height for image in sides)
        sides = [
            image.crop((0, 0, image.width, min(image.height, bottom)))
            for image in sides
        ]
        width = sides[0].width + sides[1].width + 20
        height = max(image.height for image in sides)
        both = Image.new("RGB", (width, height), "white")
        for image, left in zip(sides, (0, sides[0].width + 20), strict=True):
            both.paste(image, (left, 0))
            ImageDraw.Draw(both).rectangle(
                (left + box[0] - 2, box[1] - 2, left + box[2] + 2, box[3] + 2),
                outline="red",
                width=2,
            )
        (family / "changed").mkdir(exist_ok=True)
        both.save(family / "changed" / name)

    for stale in family.glob("sheet*.png"):
        stale.unlink()
    pages = {
        name: trimmed(Image.open(after[name]).convert("RGB")) for name in sorted(after)
    }
    for part, image in enumerate(sheets(pages, family.name), 1):
        image.save(family / f"sheet-{part}.png", optimize=True)
    return changed, sorted(after)


def trimmed(image):
    """Without the empty rows a whole-page shot ends on."""
    from PIL import Image, ImageChops

    blank = Image.new(
        "RGB", image.size, image.getpixel((image.width - 1, image.height - 1))
    )
    box = ImageChops.difference(image, blank).getbbox()
    return (
        image.crop((0, 0, image.width, min(image.height, box[3] + 24)))
        if box
        else image
    )


SHEET_BACKGROUND, SHEET_FRAME, SHEET_INK = "#1f2933", "#f5a623", "#ffffff"
SHEET_GAP, SHEET_LABEL, SHEET_HEIGHT = 28, 34, 15000


def sheets(pages: dict, family: str) -> list:
    """A family's pages down one long image, a device a row, framed and named.

    A device's page stands on the left and its dialogs beside it. Past
    SHEET_HEIGHT a new image starts, since a browser gives up on one much
    taller than that.
    """
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.load_default(size=20)
    rows: dict[str, list[str]] = {}
    for name in pages:
        rows.setdefault(name.removesuffix(".png").split("--")[0], []).append(name)

    def row_size(names: list[str]) -> tuple[int, int]:
        return (
            sum(pages[n].width + SHEET_GAP for n in names) + SHEET_GAP,
            max(pages[n].height for n in names) + SHEET_LABEL + SHEET_GAP,
        )

    parts, current, height = [], [], SHEET_GAP
    for names in rows.values():
        tall = row_size(names)[1]
        if current and height + tall > SHEET_HEIGHT:
            parts.append(current)
            current, height = [], SHEET_GAP
        current.append(names)
        height += tall
    if current:
        parts.append(current)

    width = max(row_size(names)[0] for names in rows.values()) if rows else 0
    images = []
    for part in parts:
        image = Image.new(
            "RGB",
            (width, sum(row_size(names)[1] for names in part) + SHEET_GAP),
            SHEET_BACKGROUND,
        )
        draw, top = ImageDraw.Draw(image), SHEET_GAP
        for names in part:
            left = SHEET_GAP
            for name in names:
                page = pages[name]
                label = f"{family} / {name.removesuffix('.png').replace('--', ' / ')}"
                while draw.textlength(label, font=font) > page.width and len(label) > 8:
                    label = label[:-2]
                draw.text((left, top), label, fill=SHEET_INK, font=font)
                image.paste(page, (left, top + SHEET_LABEL))
                draw.rectangle(
                    (
                        left - 3,
                        top + SHEET_LABEL - 3,
                        left + page.width + 2,
                        top + SHEET_LABEL + page.height + 2,
                    ),
                    outline=SHEET_FRAME,
                    width=3,
                )
                left += page.width + SHEET_GAP
            top += row_size(names)[1]
        images.append(image)
    return images


def compare_states(family: pathlib.Path) -> str:
    texts = [
        (family / side / "states.json").read_text().splitlines()
        if (family / side / "states.json").exists()
        else []
        for side in SIDES
    ]
    diff = "\n".join(difflib.unified_diff(*texts, *SIDES, n=2, lineterm=""))
    if diff:
        (family / "states.diff").write_text(diff + "\n")
    return diff


def compare(args: argparse.Namespace) -> int:
    out = pathlib.Path(args.out).resolve()
    shutil.rmtree(out, ignore_errors=True)
    work = out / ".work"
    work.mkdir(parents=True)
    chosen = families(args.family)
    commit, base = base_integration(args.base, work)
    sources = {"before": base, "after": ROOT / "custom_components" / "cozytouch"}

    tasks = [
        (family, side, Instance(family, side, sources[side], rank * 2 + s, work))
        for rank, family in enumerate(chosen)
        for s, side in enumerate(SIDES)
    ]
    failures: dict[tuple[str, str], str] = {}

    def take(task: tuple) -> None:
        family, side, instance = task
        started = time.time()
        try:
            instance.series(out / family["name"] / side)
        except (RuntimeError, subprocess.CalledProcessError, OSError) as err:
            detail = getattr(err, "stderr", None) or str(err)
            failures[family["name"], side] = detail.strip()[-600:]
        print(
            f"{family['name']:<14}{side:<8}"
            f"{'FAILED' if (family['name'], side) in failures else 'taken'}"
            f"{time.time() - started:6.0f}s",
            flush=True,
        )

    # The first start of a Home Assistant version installs its frontend into
    # the venv ; alone, so that no two instances install it at once.
    take(tasks[0])
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(take, tasks[1:]))

    lines = [
        "| Family | What it is | Pages | Verdict |",
        "| ------ | ---------- | ----- | ------- |",
    ]
    details, moved, summary = [], False, []
    for family in chosen:
        name, folder = family["name"], out / family["name"]
        failed = {
            side: failures[name, side] for side in SIDES if (name, side) in failures
        }
        if failed:
            moved = True
            verdict = "**failed** : " + ", ".join(failed)
            details += [
                f"### {name} : {side} failed\n\n```\n{text}\n```\n"
                for side, text in failed.items()
            ]
            changed, pages, diff = [], [], ""
        else:
            changed, pages = compare_images(folder)
            diff = compare_states(folder)
            if changed or diff:
                moved = True
                verdict = "**changed** : " + ", ".join(
                    part
                    for part in (
                        f"{len(changed)} page(s)" if changed else "",
                        "states" if diff else "",
                    )
                    if part
                )
                details.append(f"### {name}\n")
                if changed:
                    details.append(
                        "Pages : " + ", ".join(f"`{c}`" for c in changed) + "\n"
                    )
                if diff:
                    details.append(f"```diff\n{diff}\n```\n")
            else:
                verdict = "identical"
        lines.append(f"| `{name}` | {family['what']} | {len(pages)} | {verdict} |")
        summary.append(
            {
                "name": name,
                "what": family["what"],
                "pages": pages,
                "changed": changed,
                "states": bool(diff),
                "failed": sorted(failed),
            }
        )

    versions = sorted({p.read_text() for p in out.glob("*/*/version")})
    head = git("rev-parse", "--short", "HEAD").decode().strip()
    dirty = (
        " + uncommitted changes"
        if git("status", "--porcelain", "--", "custom_components").strip()
        else ""
    )
    report = "\n".join(
        [
            "## Device families, before and after",
            "",
            f"Integration at `{commit}` (before) against `{head}`{dirty} (after), "
            f"Home Assistant {', '.join(versions) or '?'}, fake cloud.",
            "",
            *lines,
            "",
            *details,
        ]
    )
    (out / "report.md").write_text(report)
    (out / "report.json").write_text(
        json.dumps(
            {"base": commit, "head": head, "ha": versions, "families": summary},
            indent=1,
        )
    )
    shutil.rmtree(work, ignore_errors=True)
    print()
    print(report)
    return 1 if args.check and moved else 0


def upload(args: argparse.Namespace) -> int:
    """The sheets and the changed pages onto the pull request, by uploads.sh."""
    out = pathlib.Path(args.out).resolve()
    report = json.loads((out / "report.json").read_text())
    ha = ", ".join(report["ha"])
    span = f"{report['base']}..{report['head']}"

    def put(image: pathlib.Path, name: str, path: str) -> None:
        # S603: the uploads CLI from the PATH, arguments built here.
        done = subprocess.run(  # noqa: S603
            [
                shutil.which("uploads") or "uploads",
                "--json",
                "put",
                str(image),
                "--pr",
                str(args.pr),
                "--repo",
                REPOSITORY,
                "--name",
                name,
                "--state",
                "after",
                "--app",
                "web",
                "--meta",
                f"path={path}"[:512],
                "--meta",
                f"ha={ha}",
                "--meta",
                f"span={span}",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode:
            raise SystemExit(
                f"uploads put {name} failed : {done.stderr.strip()[-400:]}"
            )
        print("uploaded", name)

    for family in report["families"]:
        name, folder = family["name"], out / family["name"]
        if family["failed"]:
            continue
        verdict = (
            f"{len(family['changed'])} page(s) changed"
            if family["changed"]
            else "states changed"
            if family["states"]
            else "identical"
        )
        parts = sorted(folder.glob("sheet-*.png"))
        for part in parts:
            number = part.stem.split("-")[1]
            put(
                part,
                f"family-{name}-{number}.png",
                f"{name} ({number}/{len(parts)}) : {ascii(family['what'])[1:-1]} | "
                f"{len(family['pages'])} pages after | {verdict} over {span} | HA {ha}",
            )
        for page in family["changed"]:
            put(
                folder / "changed" / page,
                f"family-{name}-changed-{page}",
                f"{name} / {page} | before left, after right, red frames what moved | "
                f"{span} | HA {ha}",
            )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    one = commands.add_parser("compare")
    one.add_argument(
        "--base", help="the ref to compare with (default: merge base with origin/main)"
    )
    one.add_argument("--out", default=str(DEFAULT_OUT))
    one.add_argument("--family", action="append")
    one.add_argument("--jobs", type=int, default=6, help="instances at once")
    one.add_argument("--check", action="store_true", help="exit 1 when anything moved")
    two = commands.add_parser("upload")
    two.add_argument("--pr", type=int, required=True)
    two.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    if args.command == "list":
        for family in families():
            print(f"{family['name']:<14}{family['what']}")
        return 0
    return compare(args) if args.command == "compare" else upload(args)


if __name__ == "__main__":
    sys.exit(main())
