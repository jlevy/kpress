# KPress Module Demo

The demo uses the KPress CLI and its built-in styles.
It needs a version of KPress that includes the devices module.

```bash
cd examples/modules
kpress build
python -m http.server --bind 127.0.0.1 --directory public 8000
```

Open `http://127.0.0.1:8000/`. The home page exercises visible kind labels, authored
titles, folds, nesting, inline devices, and an iconless catalog kind.
The icon page shows how the same mask system styles alerts and explainer devices.
The plain page provides an unused-module comparison.

Toggle a closed callout with Enter or Space.
Try a narrow viewport to see a long title wrap beside its icon.
Disable JavaScript or use print preview to see the full closed body in reading order.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
