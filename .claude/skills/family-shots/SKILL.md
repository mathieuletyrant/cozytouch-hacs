---
name: family-shots
description: Photograph every device family in a test Home Assistant before and after a change, compare the two series, and show the images in a comment on the pull request. Use before pushing any change under custom_components/ or scripts/test_ha/, when asked whether "rien n'a changé", for "les familles", "le jeu de test par famille", or for image proof on a pull request.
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
| `sauter_radiators` | ten rooms of Sauter radiators behind a Hub IO Sauter (#237) |
| `divali_neo` | two rooms of Divali Neo radiators behind a HUB Cozytouch, on the lifestyle program, a consumption series per room (#291) |
| `riva` | two Thermor Riva 5 radiators with no gateway (#233) |
| `alfea_s` | an Alfea Excellia S heat pump over Magellan, its water circuits (#110) |
| `extensa_s_duo` | an Alfea Extensa S Duo over Magellan, its tank, and a MARAPI 2 towel rail (#298) |
| `alfea_duo` | an Alfea Excellia Duo AI over Overkiz : heat pump, tank, zone (#229) |
| `alfea_extensa` | a PassAPC heat pump and zone over Overkiz, no Magellan device at all (a tester's dump) |
| `naema` | a Naema 2 Duo boiler, tank and zone, and a towel dryer, over Overkiz (#252) |
| `pagosa` | a Sauter Pagosa thermodynamic water heater and its meter over Overkiz, no Magellan device |
| `aeromax` | a Thermor Aéromax VMC 4 thermodynamic water heater beside an Alfea Excellia AI heat pump and its zone, over Overkiz (#333) |
| `duralis` | an Atlantic Duralis ACI HYB water heater with consumption, synthetic |
| `calypso` | a Calypso Split thermodynamic water heater beside a hub (#68) |
| `thermostat` | a connected thermostat behind a CozyBox, its room holding an occupancy program (#278) |
| `naviclim` | a Naviclim, five Takao M2 rooms and their nine units |
| `doris` | an Atlantic Doris towel rail on its own Wi-Fi |
| `hybrellia` | a Hybrellia hybrid heat pump over Magellan, its room and tank |
| `naema_micro` | a Naema 3 Micro gas boiler over Magellan |
| `aqueo` | an Atlantic Aqueo ACI HYB water heater, a real one beside the synthetic Duralis |

The five Overkiz families carry their account's own Overkiz setup, which
the fake cloud serves in place of its made-up heat pump : real devices,
states and declared commands, addresses and names replaced.

Only `navizone` matches hardware the maintainer can check ; the others say
what the integration makes of a reporter's dump, not that the device obeys.

## Run it

When : before pushing a change that can show on a page -- anything under
`custom_components/`, the fake cloud, a fixture -- after `scripts/check.sh`. From the repository root :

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
- Ports 8200-8221 and 8700-8721 by default ; `FAMILIES_PORT_BASE` moves them.

It writes `.test-ha-families/` (ignored by git), and prints `report.md` :

| File | What it is |
| ---- | ---------- |
| `report.md` | a row per family, with its kind : `identical`, `changed`, or `failed` |
| `<family>/sheet-<n>.png` | every page of the family after the change, side by side on one wide image, framed and named, a new image past 15 000 px |
| `<family>/changed/<page>.png` | a page that moved : before left, after right, red frame ; published as `changed/<n>.png` |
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
  own (the activity log, history graphs, relative times) and the browser
  paints every tile whole, busy machine or not : a few pixels of difference
  with no state behind them is a finding about the harness, to look into
  and not to run again until it passes. A calendar entity
  still follows the clock : a difference on `calendar.*` alone, around a
  program's slot boundary, is settled by running that family again.

## On the pull request

```bash
python3 scripts/test_ha/families.py publish --pr <n>
```

One comment on <n> carries the report and, family by family, the changed
pages (before left, after right) and the sheet ; a family that did not move
is folded. A later run rewrites that same comment.

- The images are served from a branch, `family-shots/pr-<n>` : one commit
  with no parent, holding the pictures and nothing else. It has no pull
  request and is never merged. **Keep it after <n> merges** : the comment's
  images are served from its commit, and go with it.
- `--also DIR` adds the PNGs of a folder under *Taken by hand* : the shots
  `verify-cozytouch` produced for the same pull request.
- It needs `gh` able to push a branch and comment here, nothing else : no
  token, no third party.
- The fixtures carry no reporter's name or id, so their pictures can be
  pushed. A shot taken by hand from a reporter's own dump cannot : the
  repository is public.

The `Families` workflow does the same on a pull request that carries the
`family-shots` label : the comparison, the report in the job summary, the
images as the `family-shots` artifact, the same comment. It runs when the
label is put on and at each push after that, and not at all without it --
six minutes a run is too much for every push. Put the label on when a
change can show on a page, or when the maintainer asks for the pictures ;
a local run is still where a surprise is cheap.

## Add a family

A family is added when a report shows an installation none of these stands
for, and its dump is whole (a setup, zones, every device). Do it
without being asked, in the pull request that answers the report. Still
wanted, as MEMORY.md lists them : the Lineo, an OROSI behind a CozyBox :

```bash
python3 scripts/test_ha/fixture_from_dump.py <scratchpad>/dump.json \
    scripts/test_ha/families/<name>.json --about "<devices>, issue #<n>, names and ids replaced."
```

It renumbers every id, renames zones and devices, replaces the text
capabilities, and refuses to write while an original is still readable in
the result. A raw `setupviewv2`, as the older integration's reports carry,
is read the same way. A PassAPC account brings its Overkiz setup with it : from the
dump's own `overkizSetup`, or with `--overkiz FILE` from the official
`overkiz` integration's diagnostics of the same account. Read the fixture's diff anyway before committing it. Then add
its entry to `families.json` -- `name`, `kind` (what a reader scans for :
air conditioner, radiator, heat pump, water heater...), `dump`, `what` --
and its row to the table above, and run
`compare --family <name> --base HEAD --check` twice : a family whose two
series differ with no change between them is not ready.

## What it does not prove

What `verify-cozytouch`, *What the fake does not know*, lists : the pictures
show how the integration reads what a dump reported, never how Atlantic or a
device answers a write. No write is made here at all ; drive one by hand
with `verify-cozytouch` when the change is about a control.
