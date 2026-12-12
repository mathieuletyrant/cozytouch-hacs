---
name: release-notes
description: Write release_notes/<version>.md for a Cozytouch release — what the release means for somebody running it, in their words, with a section emoji per theme. Use when the user says "release notes", "/release-notes 2026.9.21", "je vais release", or asks to prepare or rewrite a release.
---

# release-notes

The release page is the only thing most people ever read about this
integration. They are standing in HACS looking at an update button, deciding
whether to press it. The page has to answer that, and nothing else.

The version is whatever the user gave you. No version given, ask — do not
guess the bump.

## Gather

```bash
PREVIOUS=$(git describe --tags --abbrev=0)
git log --no-merges --format='%h %s' $PREVIOUS..HEAD
```

Commit subjects are written for this repo, so they already say what changed
in the present tense. They are your index, not your text. Read the bodies : a
squashed pull request hides several changes under one subject.

```bash
git log --no-merges $PREVIOUS..HEAD -- <path>
git show <sha>
```

A commit whose only effect is internal — a refactor, a test, a doc — does
not get a line. It is already in the folded commit list.

## Write

One file, `release_notes/<version>.md`. No title and no version number: the
release page puts both above it.

Written twice in that one file, English then French, each under its own
heading and with a rule between them :

```markdown
## 🇬🇧 English

**In short:** one sentence saying what this release is about.

### ✨ New

- **The thing** and what the reader now sees, in one line or two.
  *Concerns: the ranges it was seen on.*

### 🔧 Fixed

- What was broken and no longer is.

### ⚠️ Before you update

- What changes under the reader's feet.

---

## 🇫🇷 Français

**En bref :** …

### ✨ Nouveautés
### 🔧 Corrections
### ⚠️ Avant de mettre à jour
```

Bullets, one change each, the subject in bold where it helps the eye find
it. The page is scanned in a HACS dialog, not read : a paragraph hides the
one line somebody is looking for. A section with nothing in it is left out,
and a release with one real change is `In short` and nothing else.

The French is the same list, bullet for bullet, written as French and not
translated word for word ; entity and menu names are the ones Home
Assistant shows in French.

## The emoji

Three section headings, the two flags and that 📣, nothing else : ✨ what is new, 🔧
what is fixed, ⚠️ what will change under the reader's feet. None inside a
bullet. A page where every line has a sticker reads as marketing, and this
is a page people check before letting something touch their heating.

## Voice

Write to one person who owns the hardware. "Your boiler", not "users'
boilers". Say what they will see in Home Assistant, in the words the
Home Assistant UI uses.

Say what changed by the kind of thing first : "a room heated by a
radiator", "a hot water tank", "a heating circuit". The integration reads
what a device declares rather than knowing models, so a change reaches
every device of that shape.

Then say whose hardware it is, on a last line of the bullet in italics :
`*Concerns: Kelud and Riva 5 radiators.*`, `*Concerne : …*` in French. A
reader in HACS looks for their own device before anything else, and a
bullet that names none tells them nothing (maintainer, 2026-12-12). Name
the ranges the change was seen on, by the name on the box and the gateway
they hang off -- never a model id, a capability id or an issue number --
and `everyone` where it is everyone. The evidence stays in the pull
request and `docs/decisions.md`.
Concrete beats vague ("no longer offers a cool mode" beats "improved
support"), but concrete means what the reader sees, not where it came from.

If a thing is still broken and somebody will hit it, say so under ⚠️.
Otherwise leave the limits out.

Never thank anybody for their patience, never call a release exciting, and
never end on a line about what is coming next. The one exception is a
release the reader has to prepare for : that is a 📣 line at the top of each
language, above `In short`.

## Length

A line or two per bullet and its `Concerns` line, eight bullets at most per language. More means
two of them are the same change, or one of them is internal.

## Finish

Write the file, show it to the user, and say what you inferred rather than
read — they own the hardware and will catch a claim that is too strong.

Then remind them of the two steps left: merge the pull request carrying this
file and the `manifest.json` bump, then dispatch the release workflow with
the version.
