# KPress Module Demo

Validate the glossary records, build the fixture site, and serve the generated pages.

```bash
cd examples/modules
kpress definitions check glossary.json
kpress build
python -m http.server --bind 127.0.0.1 --directory public 8000
```

Open `http://127.0.0.1:8000/`.

| Sample | What to inspect |
| --- | --- |
| [Plain Markdown](content/plain.md) | Headings, links, a checklist, table, footnote and back link, and a literal code example. It needs no module assets. |
| [Structural devices](content/index.md) | Authored IDs, nested devices, inline use, an iconless kind, and a collapsed note. Try Enter and Space on its control and print with the note closed. |
| [Iconic devices](content/icons.md) | Alert and explainer kinds, mask and tone selection, and the visible labels that carry their meaning. |
| [Demo glossary](content/glossary.md) | A glossary compiled from checked records, a native same-page term link, and a teaching link to the worked example. |
| [Combined example](content/combined.md) | A worked example containing a term entry, a collapsed device and a definition link, with a base Markdown footnote. Follow the cross-page and local term links. |

On the combined page, hover over **cache key** or focus it with the keyboard for a
preview. Tab to **Full entry** or press Escape to close the preview and return focus.
With scripts disabled, follow the link directly and check that the complete device body
is visible.

KPress uses the same [paired-tag language](../../docs/kpress-block-language.md) in the
samples and in generated Markdown from host adapters.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
