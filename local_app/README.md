# Personal Ueno research workspace

The root URL now serves the repository's generated case-file artifact, with its original navigation and presentation. **Ask the case** opens the research assistant alongside it; `/assistant/` opens the full workspace. The site is built with the repository's `make_pub.py` privacy filter in a new verified cache directory. The public case file and assistant use the same active repository snapshot.

Shared presentation additions now live in `site/` and survive both hourly local syncs and external artifact rebuilds. `site/media/catalog.json` maps exact entity IDs to verified public portraits and organization logos, with source links and identity evidence. Original image bytes are served from the active publication; unmatched entities retain initials. Photos appear in graph renderers, profiles, the directory, entity chips, section galleries and print styles. The overview gallery supports expanding, searching and filtering the collection.

Every accepted portrait has individually reviewed framing in `crop: [centerXPercent, centerYPercent, heightPercent]`. One shared square source rectangle drives HTML/SVG portraits, circular avatars, the Canvas graph and the assistant SVG graph. Framing changes presentation only; original image bytes remain intact. `site/media/portrait-framing.json` preserves reviewed settings. Inspect the rendered faces before promoting a new candidate: an article's social-preview image may show a building, group or collage instead of the named subject.

`research_media.py inspect INPUT --output OUTPUT` caches public-page image candidates; `preview INPUT --output OUTPUT` downloads candidates without changing the catalog; `add INPUT` promotes successfully downloaded, reviewed records. Use plain arguments and the built-in output option rather than shell redirection so the existing approved command prefix matches. `make_media_review.py` creates a local page for inspecting originals. These are attributed third-party assets, not asserted to be openly licensed. Images identify people and organizations; they do not establish any case claim. Downloads are explicit maintenance commands, never an automatic crawler.

`financial_update.json` records the verified December 3 BCP deficit report (about USD 1.9bn, as reported by EFE/ABC and La Nación) separately from the November 20 AI model (USD 955.6m). The overview and Missing money page lead with this report. The unchanged historical assumptions, recovery scenarios and calculations retain their dates. The BCP HTML announcement corroborates balance approval and over USD 1.5bn identified assets; the linked balance workbook was not independently inspected. The agent can retrieve the same reviewed record and dossier claim C-COL-55. Later financial announcements require source review; hourly GitHub synchronization does not itself recalculate this analysis. If upstream updates its model to a newer date, that model is not overwritten by the local older report.

`enhancements.py` retains bounded presentation patches for older cached snapshots. New snapshots carry a shared-enhancements marker and use the checked-in site implementation directly, without applying the patches twice. `site/media/coverage.json` records image coverage and unresolved cases. Public artifact publication remains an external step, verified separately from repository synchronization.

Run `local_app\start.cmd`, then open http://127.0.0.1:8912/. It binds only to loopback. Stop the foreground server with Ctrl+C.

Setup on Windows with Python 3.12:

```powershell
py -3.12 -m venv local_app/.venv
local_app/.venv/Scripts/python.exe -m pip install -r requirements.txt
local_app/.venv/Scripts/python.exe local_app/server.py --port 8912
```

Ollama must be running locally on port 11434. The default answer model is `qwen3.6:27b`; choose another installed generation model in the interface, or set `UENO_MODEL` before launch. This machine already had the model installed. No model is downloaded automatically. Answer generation uses local Ollama, not a cloud inference API.

The workspace provides cited question answering, entity/relationship traversal, ontology inspection, six existing saved queries, arbitrary read-only SELECT/ASK, and an evidence inspector. Graph traversal preserves n-ary assertions and named graph provenance. A bounded view can omit additional neighbors; it is never an exhaustive proof that no path exists. No inference engine upgrades an allegation into a finding. Source confidence is about the underlying record, not guilt.

The canonical builder writes a separate generated graph under ignored `.local-assistant/`. It does not overwrite the project's published site or merge report. RDF queries run in a subprocess with a 12-second timeout and 150-row cap; SERVICE, FROM, SPARQL Update and graph mutation are unavailable. The ontology graph includes declared hierarchy and FIBO annotations. Search covers the corrected graph, repository Markdown reports/procedures and claims in the latest cumulative dossier, including its source references. It is keyword retrieval, not exhaustive legal review; linked external sources and absent original scans are not fetched. The server checks GitHub main at startup and every hour while running. The interface also has a Check for updates button. It fetches committed source into immutable snapshots under `.local-assistant/snapshots/`, builds a new graph, and atomically activates the new knowledge index only after a successful load. It never merges PRs, pushes, publishes, or overwrites the working checkout. Existing questions finish on the snapshot with which they started. Failed fetches/builds retain the prior snapshot and show a visible error; the next check retries. Restarting loads the last successfully activated snapshot before checking again. Automatic checks stop when the server or PC is off; this is not an OS scheduled task.

The agent can also request an exact-scope NeptuneMemory search for `scope/S-7eabb692948f` using the existing installation at `~/source/repos/neptune-memory`. Override its Python interpreter with `UENO_MEMORY_PYTHON` if needed. That optional lookup contacts the existing AWS memory service. Failure is reported to the agent; local graph/document functionality continues. It exposes no memory-writing tool. The app does not modify provider configuration or embeddings.

Conversation messages are saved in this browser's localStorage, with a clear control. Questions and generated answers are not logged to disk by this server. Active jobs and retrieved citation metadata are transient in memory. The server accepts only local Host values, rejects cross-origin requests and requires a per-launch token for POST requests. It serves an explicit static-file allowlist and does not expose a shell. This is a personal-machine interface, not a multiuser security boundary.

Sources: [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling), [Oxigraph store API](https://pyoxigraph.readthedocs.io/en/stable/store.html). Repository confidence, source and presumption-of-innocence rules remain authoritative for interpreting the dataset. The interface and agent derive the data cutoff from `data/updates.json`, dossier generation time/version from the latest dossier, and separate analysis cutoffs from the analysis JSON files. A new monitoring dossier does not refresh historical financial estimates. The UI reports the last successful remote check, active commit and any refresh failure. GitHub freshness does not verify the separately published Claude artifact; project memories are historical records and may predate the active repository snapshot.

Validation:

```powershell
local_app/.venv/Scripts/python.exe -m unittest discover -s local_app -p "test_*.py"
```

On this PC the original port-8910 process could not be stopped (Windows access denied). The updated app uses port 8912 with exclusive port binding. Reloading the original 8910 page redirects to 8912 through the shared static script. This redirect does not forward old API calls.

If Ollama reports a CUDA runner failure, the app retries that request once with `num_gpu=0`, preserving the prompt, tools, and citations. It keeps that model on CPU for the current server session and reports this in answer activity. Restart the app to try GPU again. CPU generation can be substantially slower. Other HTTP errors are not retried as GPU errors. This does not change Ollama, NeptuneMemory embeddings, drivers, or model files.
