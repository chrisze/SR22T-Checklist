# SR22T Checklists

[![Tests](https://github.com/chrisze/SR22T-Checklist/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/chrisze/SR22T-Checklist/actions/workflows/tests.yml)

Offline web app version of the Cirrus SR22T G7 /w FIKI checklists
(Normal / Abnormal / Emergency), built from the owner's ForeFlight
checklist export (.fmd) and audited line by line against the Cirrus
SR22T AFM (P/N 44767-001 Rev 1): 172 checklists, 1,714 steps.

<img width="220" alt="SR22T Checklists app icon" src="icon-1024.png">

**Try it on your iPhone:** https://chrisze.github.io/SR22T-Checklist/
(open the link in Safari, then Share -> Add to Home Screen)

## Features

- Works fully offline once added to the iPhone Home Screen
- One search across all three tabs (Normal / Abnormal / Emergency) — matches checklist titles and section names, falls back to searching checklist contents when nothing matches, and understands word forms, abbreviations and common misspellings ("batery" finds the battery checklists)
- AFM memory items in bold, worded verbatim from the AFM
- Linked checklists: tap the › button on a step to jump to the referenced checklist; Back returns to the step you came from
- "In Progress" section: checklists you have started float to the top of the list with their progress
- Check marks and the open checklist persist between launches; the screen stays awake while a checklist is open
- Automatic night mode (follows the iPhone, or force it with the ◐ / ☾ / ☀ button)
- Audited line by line against the Cirrus SR22T AFM (P/N 44767-001 Rev 1)

## Use

Open the site in Safari, then Share -> Add to Home Screen.
On the first visit the app caches itself on the device; after that it
opens and runs fully offline. Check marks are stored on the device
until Reset / Reset All.

Search matches checklist titles and section (group) names across
all three tabs at once.

## ForeFlight (.fmd)

The same checklists as a ForeFlight checklist file, generated from the
same source data as this app (round-trip verified on every build):

Download: https://github.com/chrisze/SR22T-Checklist/raw/main/SR22T-Checklists.fmd

To import into ForeFlight on the iPhone:

1. Tap the download link in Safari and download the file.
2. Open the Files app, find SR22T-Checklists.fmd in Downloads, tap it
   and open it with ForeFlight (or long-press -> Share -> ForeFlight).
3. In ForeFlight, go to More -> Checklists: the set "Cirrus SR22T G7
   /w FIKI" appears, ready to use.

Importing adds a new set; if you already have a set with that name,
delete or rename the old one in ForeFlight first to avoid duplicates.

## Icon

Single bold white check with underline (SVG line artwork, embossed
with a warm highlight and shade) over a metallic Zanzibar Sunset
gradient sampled from the owner's SR22T paint, drawn for this app.
Published as icon.svg; the large render above is icon-1024.png. The repo is managed through an API that accepts text files
only, so a real binary PNG cannot be committed — and iOS rejects SVG
bytes served as a PNG. The page's apple-touch-icon therefore points to
images.weserv.nl, which renders icon.svg to a genuine 180x180 PNG.
