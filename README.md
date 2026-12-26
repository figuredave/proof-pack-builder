# PROOF PACK BUILDER — Photograph the Page, Then Make the Claim

*Technical name: Provenance-stamped evidence capture (web archiving).*

![Proof Pack Builder](proof-pack-builder.png)


Part of The Jacket — a wearable AI system for Muse.

**The family — one system, every piece on its own page:**

- [The Jacket](https://github.com/figuredave/the-jacket-muse) — the whole system these pieces came from
- [Grid Judge](https://github.com/figuredave/grid-judge) — see the exact thumbnail tile phones serve, pass or fail, before you post
- [Never-Twice Bank](https://github.com/figuredave/never-twice-bank) — a content bank that refuses duplicates by record — nothing the same twice
- [Profile Doctor](https://github.com/figuredave/profile-doctor) — reads your public profile pages with cold eyes and flags what a stranger can't see

## The law it comes from

A claim by itself is just words. Nobody has to believe your word — and
they shouldn't have to. Proof means pictures of the actual thing: the
live page itself, photographed as it stood, with its address and the
time of the photograph printed on it.

This tool exists because of a real day: a man said "I made my own code,"
and the words alone convinced nobody. What convinced people was
photographs of the actual code page and the actual contributors page,
posted together with the claim. Proof Pack Builder makes that a
one-command habit instead of an afternoon of manual screenshots.

## What it does

Give it one or more public web addresses. It will:

1. Open each page in a real browser and photograph the **whole page**,
   top to bottom — not just the first screen.
2. Print the page's address and the exact capture time on a band across
   the top of every photograph, so the proof travels with the picture.
3. Bind everything into **one PDF** (`proof-pack.pdf`): a cover page
   listing what was captured and when, then one stamped photograph
   per page.
4. Keep the individual photographs (stamped and raw) and an
   `index.json` record beside the PDF.

## How to run it

```
proofpack.py <url> [<url> ...] --out <dir>
```

Example:

```
proofpack.py https://example.com https://example.com/about --out my-pack
```

It needs Python with **Playwright (Firefox)** and **Pillow** installed.
In the sandbox city it runs under the shots venv:

```
~/workspace/sandbox/shots-venv/bin/python proofpack.py <url> --out <dir>
```

Exit codes tell the truth:

- `0` — every page captured.
- `2` — some pages failed. The pack still builds from the ones that
  worked, and every failure is named on the cover page and in
  `index.json`, with the real error.
- `1` — nothing was captured, or the command was wrong. A run that
  captured nothing reports **NOT-RUN**, never success.

## What it does NOT do

- **It does not prove a page is true.** It proves what a page *showed*
  at a stated time. A photograph of a lie is still a photograph of a
  lie — judging the claim is still your job.
- **It does not sign in anywhere.** Public pages only. Anything behind
  a login is out of reach, on purpose.
- **It does not edit the captures.** The raw photograph is kept beside
  the stamped one, byte for byte as the browser took it.
- **It does not post or upload anything.** It builds a pack on your own
  disk. Sharing it is your decision, made by you.
- **It does not make old captures new.** Every photograph carries its
  own capture time. If the page changed since, take a new pack — the
  timestamps are the honesty.
