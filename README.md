# SR22T Checklists

[![Tests](https://github.com/chrisze/SR22T-Checklist/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/chrisze/SR22T-Checklist/actions/workflows/tests.yml)

Offline web app version of the Cirrus SR22T G7 /w FIKI checklists (Normal / Abnormal / Emergency), built from the owner's ForeFlight checklist export (.fmd) and audited line by line against the Cirrus SR22T AFM (P/N 44767-001 Rev 1): 172 checklists, 1,714 steps.

<img width="400" alt="SR22T Checklists on the iPhone home screen" src="https://github.com/user-attachments/assets/71b5da8c-1561-49ef-adaa-8081932369b0">

## Use

Open the site in Safari, then Share -> Add to Home Screen. On the first visit the app caches itself on the device; after that it opens and runs fully offline. Check marks are stored on the device until Reset / Reset All.

Search matches checklist titles and section (group) names across all three tabs at once.

## Icon

Single bold check with underline (SVG line artwork on coral red, drawn for this app), published as icon.svg. The repo is managed through an API that accepts text files only, so a real binary PNG cannot be committed — and iOS rejects SVG bytes served as a PNG. The page's apple-touch-icon therefore points to images.weserv.nl, which renders icon.svg to a genuine 180x180 PNG.
