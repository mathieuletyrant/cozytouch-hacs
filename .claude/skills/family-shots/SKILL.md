---
name: family-shots
description: Photograph every device family in a test Home Assistant before and after a change, compare the two series, and show the images in a pull request of their own. Use before pushing any change under custom_components/ or scripts/test_ha/, when asked whether "rien n'a changé", for "les familles", "le jeu de test par famille", or for image proof on a pull request.
---

# family-shots

One command starts a throwaway Home Assistant per device family, twice --
the integration as the base branch has it, then the working tree's -- and
takes the same series from both : every device page, the dialog of every
climate and water heater entity, every entity's state. Identical series
prove a change showed nowhere ; a difference is framed in red, before beside
after. Nobody's account is involved : `verify-cozytouch` says what the fake
cloud is, and is still the skill for driving one instance by hand.

## The families

`python3 scripts/test_ha/families.py list` prints them from
`scripts/test_ha/families/families.json`. Each is a dump that stands for one
kind of installation :

| Family | What it stands for |
| ------ | ------------------ |
| `navizone` | the maintainer's own : HUB Navizone and ducted rooms |
| `takao` | Takao M2 splits behind a Hub IO Atlantic (#246) |
| `murao` | Murao Access splits behind a Hub IO Atlantic (#224) |
| `radiators` | ten rooms of electric radiators behind a Hub IO Sauter (#237) |
| `riva` | two Thermor Riva 5 radiators with no gateway (#233) |
| `alfea_s` | an Alfea Excellia S heat pump over Magellan, its water circuits (#110) |
| `passapc` | an Alfea Excellia Duo AI, read over the fake's Overkiz (#229) |
| `water_heater` | a Duralis ACI HYB with consumption, synthetic |
| `calypso` | a Calypso Split thermodynamic water heater beside a hub (#68) |

Only `navizone` matches hardware the maintainer can check ; the others say
what the integration makes of a reporter's dump, not that the device obeys.

## Run it

When : before every push that touches `custom_components/` or
`scripts/test_ha/`, after `scripts/check.sh`. From the repository root :

```bash
python3 scripts/test_ha/run.py setup        # once : the Home Assistant venv
python3 scripts/test_ha/families.py compare # every family, about ten minutes
```

- `--family NAME`, repeatable, for the families a change is about while
  working ; the whole set before the push.
- `--base REF` compares with something other than the merge base with
  `origin/main`. `--base HEAD` is the harness against itself.
- `--check` exits 1 when anything moved : for a refactor, where nothing may.
- It needs Pillow and Playwright. Where the system Python has no Pillow, run
  it with `.venv-ha/bin/python` ; where `require('playwright')` fails,
  `export NODE_PATH=$(npm root -g)` after `npm install -g playwright`.
- Ports 8200-8217 and 8700-8717 by default ; `FAMILIES_PORT_BASE` moves them.

It writes `.test-ha-families/` (ignored by git), and prints `report.md` :

| File | What it is |
| ---- | ---------- |
| `report.md` | a row per family : `identical`, `changed`, or `failed` |
| `<family>/sheet-<n>.png` | every page of the family after the change, side by side on one wide image, framed and named, a new image past 15 000 px |
| `<family>/changed/<page>.png` | a page that moved : before left, after right, red frame |
| `<family>/states.diff` | entities that appeared, left, or changed state or attributes |

## Read the result

- **Open every `changed/` image and every `states.diff` with Read.** Each
  difference is either what the change meant, or a bug. Say which in the
  pull request body, family by family ; never push with a difference you
  cannot explain.
- A change meant for one family that shows in another is the finding this
  exists for.
- `failed` is a Home Assistant that did not start or a page that did not
  load : the row's details quote the error, `run.py` and
  `verify-cozytouch`, *Doctor*, are how to look closer.
- A page compares pixel for pixel because the shots hide what moves on its
  own (the activity log, history graphs, relative times). A calendar entity
  still follows the clock : a difference on `calendar.*` alone, around a
  program's slot boundary, is settled by running that family again.

## On the pull request

```bash
python3 scripts/test_ha/families.py publish --pr <n>
```

The pictures get a pull request of their own : a branch
`family-shots/pr-<n>`, the head of <n> and one commit on top that adds
`family-shots/` -- the report, each family's sheets, each changed page, the
state diffs. It targets the head branch of <n>, so its diff is the pictures
alone and GitHub draws every one in *Files changed* ; its body carries the
report, the changed pages inline and a link to each sheet, and names #<n>,
which puts a link to it on <n> itself. Say so in <n>'s body in one line.

- It is rewritten by force at every run and **never merged** ; close it when
  <n> merges or closes, and delete its branch.
- `--also DIR` adds the PNGs of a folder under *Taken by hand* : the shots
  `verify-cozytouch` produced for the same pull request.
- It needs `gh` able to push a branch and open a pull request here, nothing
  else : no token, no third party.
- The fixtures carry no reporter's name or id, so their pictures can be
  pushed. A shot taken by hand from a reporter's own dump cannot : the
  repository is public.

The `Families` workflow runs the same comparison on every pull request that
touches the integration or the harness, writes the report to the job
summary, keeps the images as the `family-shots` artifact and publishes them
the same way. A local run is still worth it before pushing : it is where a
surprise is cheap.

## Add a family

A family is added when a report shows an installation none of these stands
for, and its dump is whole (a setup, zones, every device). Do it
without being asked, in the pull request that answers the report. Still
wanted, as MEMORY.md lists them : a gas boiler over Magellan, a thermostat,
a towel rack, the Lineo, an OROSI behind a CozyBox :

```bash
python3 scripts/test_ha/fixture_from_dump.py <scratchpad>/dump.json \
    scripts/test_ha/families/<name>.json --about "<devices>, issue #<n>, names and ids replaced."
```

It renumbers every id, renames zones and devices, replaces the text
capabilities, and refuses to write while an original is still readable in
the result. Read the fixture's diff anyway before committing it. Then add
its entry to `families.json` and its row to the table above, and run
`compare --family <name> --base HEAD --check` twice : a family whose two
series differ with no change between them is not ready.

## What it does not prove

What `verify-cozytouch`, *What the fake does not know*, lists : the pictures
show how the integration reads what a dump reported, never how Atlantic or a
device answers a write. No write is made here at all ; drive one by hand
with `verify-cozytouch` when the change is about a control.
