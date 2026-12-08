# Screenshot paste

In the dashboard, take a screenshot, then press **Ctrl+V** on the page. The attachment appears as a larger preview; click it to open the full-size image. Add your instruction and send as usual.

In a dashboard agent CLI, take a screenshot with Snipping Tool (????), return focus to the CLI and press **Ctrl+V**. The helper saves a PNG in the current project's `CLI Attachments` folder and inserts `[Screenshot: "full/path.png"]` in the composer. Add your instruction and send normally. This is a readable local image reference, not a native inline image attachment or thumbnail. Codex and Claude can open that image file when handling the instruction. The helper does not press Enter or replace the clipboard. Ordinary text paste is unchanged.

A valid bound project folder is required, and the current binding is read for every paste. Files have unique names and remain available to the conversation. Image references are saved only when you explicitly paste an image in the focused owning console.

New dashboard agent windows load the updated helper automatically. Existing windows can receive the updated helper without restarting the CLI using the maintenance attachment entry point in `console_image_paste.py`. It preserves pending composer text. A per-console lock prevents duplicate current helpers. The helper exits with its owning runner. No background maintenance schedule is installed.

The bridge supports native Windows console windows created by this dashboard. Right-click Paste and other terminal hosts are unchanged. `image-paste.json` in the owning session records readiness, the last saved image path, or an export error. If export fails, native Ctrl+V forwarding is attempted as a last resort; the image remains on the clipboard. Pasting into the dashboard remains available.

Verification: 71 Python tests passed, including bound-project isolation and saved PNG pixel checks. An isolated native-console test verified Unicode reference input, no Enter/newline, helper lifecycle and duplicate exclusion. Actual Snipping Tool paste and image reading inside an active CLI still await the Owner's check; the exact native clipboard failure has not been established.
