# Refresh runbook (for the agent that reviews, merges and republishes)

Run after each bot delivery. Everything is done from a clone of `VictorJServin/ueno-case-graph`. The public page is the artifact **"Ueno Bank Case File"**, slug `0db7f651-2eb0-4d14-bb00-da23bccae955`, which is shared publicly (anyone with the link). It must stay public and keep its files; step 4 says how to publish with the tools your session has. `CLAUDE.md` at the repository root explains how the whole project fits together.

Rules that do not bend: the page names people facing unproven allegations; nothing is published that breaks `SPEC.md` or the editorial rules in `docs/BOT_HANDOFF.md`; never publish from a failing build; never force-push; never edit rows that are already on `main` (corrections are new rows).

## 0. Is there anything to do?

List open pull requests: `gh api repos/VictorJServin/ueno-case-graph/pulls --jq '.[] | {number,title,head:.head.ref}'`. In a session with no `gh` CLI, use the GitHub tools instead (`list_pull_requests` with `state: open`; `pull_request_read` with `get_check_runs` for the checks in step 1).
No open pull request from `bot/inbox` means nothing to do: stop, change nothing, report "no new delivery".

## 1. Review the delivery (do not skip)

Read `inbox/runs/<run>.json` and every new line in `data/raw/bot.*.jsonl` on the branch.

Stop without merging, and report to the owner, if any of these is true:
- the pull request's checks are not green (workflow `validate`, which shows up as one or two check runs named `check`);
- the diff touches anything outside `inbox/` and `data/raw/bot.*.jsonl`, or changes or deletes existing lines;
- a row breaks an editorial rule: an accusation stated as fact; a named relative or private person who is not a party to an official act; an ID number, address, date of birth, health detail or account number; third-party criminal history; an unverified accusation against a named person; a social-media link as the source; missing "presumed innocent" where a named person is under suspicion;
- a figure looks off by a factor of a thousand (guaraní "millones" versus "mil millones").

Items in `needs_human` do not block by themselves. Read them: if one says a row may break a rule, treat it as a stop; if it is a note about an unreconciled figure or a pending outcome, carry on and repeat the list in your report.

## 2. Merge and apply

```
gh api -X PUT repos/VictorJServin/ueno-case-graph/pulls/<n>/merge -f merge_method=squash
#   (no gh CLI: merge_pull_request with merge_method "squash" and expectedHeadSha = the head you reviewed)
git pull --rebase origin main
pip install --break-system-packages -r requirements.txt
python3 tools/apply_run.py          # logs the run in data/updates.json ("What's new")
```

If an event's `parties` list holds an id with no entity row, add the row to `data/raw/fix.entities.jsonl` (same shape as other entity rows, sourced to the event's source). When the bot instead left a party out because it has no vocabulary id and said so in `needs_human` (for example "consider adding an `auth:…` entity"), do not add it: the event row cannot be edited to use it, so it is the owner's decision. Repeat the item in the report.

Payouts tab: if the manifest's `payouts` list is not empty, update the matching text and `refs` in `data/build_payouts.py` (and its `as_of` date). Change only what the new rows support; every sentence there must rest on a row id. If you are not sure how a point changes the tab, leave the tab as it is and say so in the report.

Update the two "data to <date>" / "public reporting up to <date>" strings in `site/js/overview.js` and `site/js/app.js` (English and Spanish) to the run's date. A second delivery on the same day leaves them as they are.

## 3. Build and check

```
make check      # rows, graph, SHACL, vocabulary, payouts, updates, JavaScript syntax
make queries    # six saved queries must each return rows
make test       # end-to-end tests
make pub        # public copy; must end with "still mentioning: []"
```

Any failure: fix it if the cause is in your own edits; otherwise stop and report. Then run `node tools/render_check.js --updated "<day month year of this refresh, e.g. 28 Nov 2026>"`: it serves `pub/` and loads `#overview`, `#payouts`, `#timeline` and `#missing` in headless Chromium; each must render and the overview must show the new "Updated" time. The date is the day the refresh ran (`executed_at` of the newest entry in `data/updates.json`), in the machine's time zone. A failed request to `fonts.googleapis.com` is the sandbox's network limit, not a fault. Without Playwright, do the same by hand: serve `pub/` and load the four views with `/usr/bin/google-chrome --headless=new --no-sandbox --dump-dom`.

`make check` usually rewrites `data/merge_report.md`; commit it with the rest.

## 4. Commit, push, publish

Commit (title `Apply bot run <run>`, ending with the `Co-Authored-By:` line for Claude) and push to `main`. Then publish from `pub/`. Always send `data/graph.json`, `data/graph.trig.txt`, `data/graph.ttl.txt`, `data/stats.json`, `data/README.md`, `data/updates.json`, `data/payouts.json`, plus any file under `js/`, `css/` or `index.html` that changed.

Which tools you have depends on the session. Use the first of these that exists:

**A. `publish_files`, `get_artifact`, `list_files`.** Call `list_files` and `get_artifact` first; every publish passes `shared_live: "public"`, `artifact_title: "Ueno Bank Case File"` and the current `base_version` from `get_artifact`.

**B. The `Artifact` tool** (no `shared_live`, `artifact_title` or `base_version` parameters; this is expected, not a reason to stop).
1. Before: `action: "list"`, `scope: "files"`, `url: https://claude.ai/code/artifact/0db7f651-2eb0-4d14-bb00-da23bccae955`. Note the file count (33 at the time of writing) and that it says "shared with anyone with the link". If it is not shared that way, stop and report: the tool cannot change sharing.
2. Read the page once (`action: "read"` with the same `url`, no `path`); a publish to an artifact the session has not read is refused.
3. Publish: `action: "publish"`, the same `url`, `file_path: <repo>/pub/index.html`, `root: <repo>/pub`, and `files` mapping each path above to itself (`"data/graph.json": "data/graph.json"`, …). The page must be sent even when only data changed; a publish with `files` alone is refused. Files left out are kept.
4. After: list the files again. The artifact must still be shared with anyone with the link, the file count must not have dropped, and the sha256 of each data file you sent must match the one in `pub/`. `index.html` never matches, because the service wraps the page in an outer document.

With tool B the artifact's title is the page's `<title>` tag ("Ueno Bank case: the record, the statement and the press"); a `title` parameter is ignored. Leave the tag alone and say in the report which tool you used.

With neither tool: main is already updated, so say in the report that the page was not republished. The next successful publish carries everything.

## 5. Report

Send the owner a short message: which run was applied, how many rows, the "what's new" lines, anything from `needs_human`, anything you left undone, and the triple count. If you stopped at step 1 or 3, say exactly why and what you need.

## Not part of the refresh

The missing-money estimate, the charges table on the Legal analysis tab, the written reports, and anything in `analysis/`. Do not touch them unattended.
