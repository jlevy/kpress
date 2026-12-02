# KPress Module Demo

The demo uses the KPress CLI and its built-in styles.
It needs KPress with the devices and definitions modules.
Validate the term records before building the site.

```bash
cd examples/modules
kpress definitions check glossary.json
kpress build
python -m http.server --bind 127.0.0.1 --directory public 8000
```

Open `http://127.0.0.1:8000/`. The home page exercises visible kind labels, authored
titles, folds, nesting, inline devices, and an iconless catalog kind.
The icon page shows how the same mask system styles alerts and explainer devices.
The plain page provides an unused-module comparison.

The glossary loads checked records from `glossary.json`. The home page links to an entry
on the glossary page.
Hover over **cache key** or focus the link with the keyboard for a preview.
Tab to **Full entry** or press Escape to close the preview and return focus.
Touch and script-free browsers can follow the original link to the same entry.

Toggle a closed callout with Enter or Space.
Try a narrow viewport to see a long title wrap beside its icon.
Disable JavaScript or use print preview to see the full closed body in reading order.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
