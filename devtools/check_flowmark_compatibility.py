"""Verify that the pinned formatter preserves KPress's Markdown boundaries."""

from __future__ import annotations

import subprocess
import sys
from difflib import unified_diff
from pathlib import Path

from kpress.format.markdown import parse_markdown
from kpress.publish import load_config

SOURCE = """\
- > <k-block kind="tip" id="quoted-tip" title="A long first sentence. Another sentence.">
  >
  > **The first paragraph.**
  >
  > The second paragraph in the same quote and list item.
  >
  > </k-block>

<k-block kind="glossary">

</k-block>

::: concepts
- Alpha
- Beta

:::

```markdown
<k-block kind="tip">

This example must remain code.

</k-block>
```

Inline math $s(n) \\ge \\sqrt{n}$ and a citation.[^note]

A second citation has its own label.[^another]

[^note]: Preserve the footnote.

[^another]: Preserve the second footnote.
"""


def main() -> None:
    modules = load_config(Path("examples/modules/kpress.yml")).format.modules
    # --auto adds these flags plus in-place writes, which are unavailable on stdin.
    formatted = subprocess.run(
        [*sys.argv[1:], "--semantic", "--cleanups", "--smartquotes", "--ellipses", "-"],
        input=SOURCE,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    before = parse_markdown(SOURCE, title="Flowmark probe", modules=modules)
    after = parse_markdown(formatted, title="Flowmark probe", modules=modules)
    if before.diagnostics or after.diagnostics or before.module_usage != after.module_usage:
        raise SystemExit(f"Flowmark changed module usage or diagnostics: {after.diagnostics!r}")
    if before.html != after.html:
        diff = unified_diff(
            before.html.splitlines(), after.html.splitlines(), "KPress", "KPress after Flowmark"
        )
        raise SystemExit("\n".join(diff))


if __name__ == "__main__":
    main()
