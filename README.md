<h1 align="center">Slack to LLM</h1>

<p align="center">
  <img src="docs/pipeline.svg" alt="Slack → TOON → Claude pipeline" width="600"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.12+-3776ab?style=flat-square&logo=python&logoColor=white" alt="Python 3.12+"/>
  <img src="https://img.shields.io/badge/uv-package%20manager-de5fe9?style=flat-square&logo=astral&logoColor=white" alt="uv"/>
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="License"/>
</p>

<p align="center">Export Slack messages into <b>TOON</b> format — a flat, threaded text format designed to be fed directly into Claude as project context.</p>

## Quickstart

```bash
# Install dependencies
uv sync

# Download slackdump binary into ./bin/
# https://github.com/rusq/slackdump/releases
```

### Authenticate with Slack

slackdump uses browser-based login — no Slack app or API token setup needed:

```bash
./bin/slackdump login
```

This opens **EZ-Login 3000**: a browser window where you sign in to your Slack workspace normally (including SSO/Google). Credentials are saved locally for future runs.

> If browser login doesn't work (e.g. headless server), you can manually provide a token + cookie in a `.env` file next to the binary:
> ```
> SLACK_TOKEN=xoxc-...
> COOKIE=xoxd-...
> ```
> Grab these from your browser's dev tools on an active Slack session.

### Configure channels

Create a `channels.yaml` listing the channels and DMs you want to sync:

```yaml
workspace: my-company

channels:
  - id: C04A8SL2NNE
    name: engineering
  - id: C07KRFQ3PBZ
    name: incident-response
  - id: C09BN4T12XY
    name: product-launches

dms:
  - id: D05HJ7QRMVZ
    name: dm-alice
  - id: C0AH83YSDK6
    name: mpdm-alice--bob--carol-1
```

Channel and DM IDs are the `C...` / `D...` codes from the Slack URL when you open a conversation (e.g. `app.slack.com/client/T.../C04A8SL2NNE`).

### Run

```bash
./sync.sh              # archive → export → convert
./sync.sh --with-files # include file attachments
```

Output lands in `toon/` — one `.txt` file per channel, ready to drop into a Claude project.

## TOON format

Each file is a chronological list of messages with threads inlined:

```
[2025-06-03 14:22] @alice: standup — shipped the new auth flow
  https://app.slack.com/archives/C0ABC/p1717423320
  [14:25] @bob: nice, does it handle the OAuth edge case?
    https://app.slack.com/archives/C0ABC/p1717423520
  [14:31] @alice: yep, added a retry with backoff
    https://app.slack.com/archives/C0ABC/p1717423860

[2025-06-03 15:10] @carol: heads up — GPU 3 is down again
  https://app.slack.com/archives/C0ABC/p1717426200
```

Every message includes a Slack permalink so Claude can cite sources.

## Project structure

```
sync.sh               # main pipeline script
channels.yaml         # which channels/DMs to sync
src/slack_export/     # JSON → TOON converter
pdf-export/           # HTML-to-PDF tooling for reports
tests/                # unit + e2e tests
```

## Example uses

I used this to have Claude report on pain points of our research team, based on their conversations in Slack. 

![](./docs/image.png)

Since HTML webpages are hard to share, I used a script to convert it to a PDF the team could quickly preview in slack. See [HTML-TO-PDF.md](HTML-TO-PDF.md) for converting rich HTML reports into dark-themed, multi-page PDFs.
