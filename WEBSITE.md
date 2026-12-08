# Online SOP

Website: https://ninawntung.github.io/2d-agent-team-handover/

Repository and download: https://github.com/ninawntung/2d-agent-team-handover

GitHub Pages publishes main:/docs. docs/index.html is the approved root SOP copied unchanged except for a download/repository footer before </body>. Its inline styles, content, carousel and scripts are preserved. The root SOP is the offline master. After an approved master update, synchronize docs/index.html and retain that web-only footer; update HANDOVER-MANIFEST.json and commit/push. .nojekyll disables Jekyll processing. Only docs is deployed; desktop tools require local installation.

The standalone `logo-layout-guide.html` (the detailed guide for SOP job card 4) is mirrored to `docs/logo-layout-guide.html`; each copy has its own identical `assets/logo-guide/` folder with `tool/` (an unmodified copy of `Logo Agent/logo-layout-tool.html` plus the demo-only `logo-bridge.js` it loads through its own script hook) and `shots/` (real screenshots of each step, for print and reading without JavaScript). Keep both guide copies and asset hashes synchronized, and recopy the tool when the Logo Agent tool changes. The guide drives the real tool in an iframe (fully sandboxed on the website); the demo bridge switches off saving, exporting, downloads and folder access and makes no local-service connection. All example logos and the example backdrop are fictional and drawn in memory; no client logos are published.
