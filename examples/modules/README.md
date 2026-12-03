# KPress Explainer and Module Demo

The explainer renders the maintained KPress README, Features guide, and technical
design. Open **Features** to try the renderer, optional modules, and host extensions in
embedded samples. Each preview links to a full sample with its own source views.
Run it from the repository root with KPress installed.

```bash
python examples/modules/build.py --serve
```

Open the printed URL. Choose **Rendered**, **Source**, or **HTML** for the current
document. Both source views are syntax-highlighted.
Use `python examples/modules/build.py OUTPUT_DIR` for a static copy, with `index.html`
as its entry point. Serve the output directory over HTTP. The wrapper reads the current
source files at build time.
Edit the original Markdown to update the site.
The site-specific code is in [build.py](build.py), the
[chrome template](templates/explainer.html), and [explainer.css](explainer.css).
The reading and format navigation implements the
[suggested publication design](../../docs/design-publication-system.md).

## Review the GitHub Pages Homepage

Download the `github-pages` artifact from the **GitHub Pages** workflow on the PR. Unzip
the download and unpack `artifact.tar` into a directory.
With KPress installed, run `python examples/modules/build.py --serve DIRECTORY` from the
repository root and open the printed URL. This serves the exact archive at `/kpress/`
with versioned asset caching.
Check Overview, Features, and Design in all three formats.
Open the math sample in Features and compare its drawing and Markdown source in the full
sample. The archive includes `.nojekyll`, the `_kpress` assets, and the original fixture
pages under `samples/`.

## Publish to GitHub Pages

1. Once the deployment workflow is on `main`, set **Settings → Pages → Source** to
   **GitHub Actions**. Restrict the `github-pages` deployment environment to `main`.
2. Run **Actions → GitHub Pages → Run workflow** on `main`. The workflow builds and
   deploys a fresh `github-pages` artifact.
   Pull requests and pushes to `main` build review artifacts.
3. Open the URL on the deployment job and check the homepage, a nested sample, and its
   source view. The default project URL is `https://jlevy.github.io/kpress/`.

[Workflow](../../.github/workflows/pages.yml) ·
[GitHub Pages setup](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## Build the Sample Site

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
| [Reading and print](content/presentation.md) | Reading fonts, light and dark themes, nested contents, responsive tables, and the browser’s print layout. |
| [Structural devices](content/index.md) | Authored IDs, nested devices, inline use, an iconless kind, and a collapsed note. Try Enter and Space on its control and print with the note closed. |
| [Iconic devices](content/icons.md) | Alert and explainer kinds, mask and tone selection, and the visible labels that carry their meaning. |
| [Demo glossary](content/glossary.md) | A glossary compiled from checked records, a native same-page term link, and a teaching link to the worked example. |
| [Combined example](content/combined.md) | A worked example containing a term entry, a collapsed device and a definition link, with a base Markdown footnote. Follow the cross-page and local term links. |
| [Mathematics](content/math.md) | Inline and display TeX, with the separating-axis argument and an exact bound for packing 51 squares. |
| [Mermaid](content/diagrams.md) | A fenced diagram and readable source fallback. The explainer adds a drawing rendered with the locked Mermaid version. |

The [static-site extension demo](../static-site/content/extensions.md) supplies the
Features guide’s widget and behavior sample.
It ships its original site JS and CSS.

On the combined page, hover over **cache key** or focus it with the keyboard for a
preview. Tab to **Full entry** or press Escape to close the preview and return focus.
With scripts disabled, follow the link directly and check that the complete device body
is visible.

KPress uses the same [paired-tag language](../../docs/kpress-design.md#block-language)
in the samples and in generated Markdown from host adapters.

<!-- This document follows common-doc-guidelines.md.
See github.com/jlevy/practical-prose and review guidelines before editing.
-->
