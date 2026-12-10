fix: log-outbox
kind: feature
off: env.MADEIRA_LOG_OUTBOX = 0
test-default: on
games: all
retest: none (needs a device check: airplane-mode send, kill-app mid-upload, big zip)
status: written (NOT compiled: LogOutbox.swift is new and unbuilt; the PC typecheck is the build thread's step)

Cameron Dec 10 2026: "i want every log, no matter what"; "just show a log share and say the logs have been sent"; Get Help stays as an optional button.
SERVER IS LIVE (version dd33fd98, Dec 10): POST /logs (no limits, no Sentry, R2 logs/<day>/<id>/), body copies intake/, refusals rejects/, throws errors/. Off: LOG_INTAKE = "off".

App hooks to add (each one line; the file is LogOutbox.swift):
1. MadeiraApp, after LogTrail.install(): LogOutbox.shared.start()
2. CrashReports.post(): after the body is written, LogOutbox.shared.enqueue(kind: "crash-report", data: body, game: request.game ?? "", contentType: "application/json")
3. GetHelp.send() (GetHelpView.swift ~149): LogOutbox.shared.enqueue(kind: "help-report", data: body, game: request.game, contentType: "application/json", id: <the request id>) EVEN WHEN keep_report is 0 (his call: every log). Change the consent wording to say the logs are sent.
4. GetHelpUpload.send() after keepZip(): LogOutbox.shared.enqueue(kind: "help-zip", fileAt: zip, game: title, id: requestID)
5. After a game ends badly (the [game-end]/last-run crash path that opens Get Help): build the same logs zip, enqueue(kind: "auto-logs", ...) with NO tap, then show LogsSentNote(zip: thatZip) in place of the old "Send logs" prompt. The Get Help button stays beside it.
6. Settings > Logs: a "Share logs" row that makes the zip, enqueues it (kind "share-logs") and shows LogsSentNote.
7. ConfigCatalog: add env.MADEIRA_LOG_OUTBOX (bool, default 1), category "App & front end".

Why logs were lost before (checked in the 0.2.181 source + server code; the specific BF2 player's lost report is UNPROVEN, see thread):
- Get Help report reaches R2 only if the player ticks "keep report"; a 429/413/400/401 answer is final and the app deletes its copy (CrashReportsCore.keepForLater: only no-answer and 5xx are kept).
- /crash and /help refusals before the archive step left no copy; the per-IP caps (crash 30/day) hit phones behind one carrier IP.
- The zip upload gave up on any final answer (404/413) and had no retry at all for the report itself.
