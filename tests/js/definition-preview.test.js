import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let importCounter = 0;

// The path stays a template with a variable segment, as in the core module tests:
// Vite resolves that form to a file URL the test loader can import.
async function importModule(relativePath) {
  importCounter += 1;
  const moduleUrl = new URL(
    `../../src/kpress/format/static/modules/definitions/${relativePath}`,
    import.meta.url,
  );
  return import(`${moduleUrl.href}?test=${importCounter}`);
}

const importPreview = () => importModule("preview.js");

const POOL = `
<template class="kpress-term-previews" data-kpress-term-previews>
  <div data-kpress-term-preview="dag" data-kpress-term-href="glossary.html#term-dag"
       data-kpress-term-label="directed acyclic graph">A <strong id="x">DAG</strong> has no cycle.</div>
</template>`;

function page() {
  document.body.innerHTML = `
    <article class="kpress"><div class="kpress-prose">
      <p>A <a class="kpress-term-link" data-kpress-term="dag" href="glossary.html#term-dag">DAG</a> and
         <a class="kpress-term-link" data-kpress-term="nope" href="#term-nope">nope</a>.</p>
      <p><a href="#after" id="after-link">After</a></p>
      ${POOL}
    </div></article>`;
}

function pointer(type, pointerType = "mouse") {
  return new PointerEvent(type, { bubbles: false, pointerType });
}

async function setup() {
  // Import first, so the runtime's own binding runs before this page exists.
  const preview = await importPreview();
  page();
  const dispose = preview.initDefinitionPreviews(document);
  const link = document.querySelector('a[data-kpress-term="dag"]');
  const panel = link.nextElementSibling.querySelector(".kpress-term-preview");
  return { ...preview, dispose, link, panel };
}

beforeEach(() => {
  document.body.innerHTML = "";
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("definition previews", () => {
  it("reads the pool and strips ids from preview content", async () => {
    page();
    const { readPreviewPool } = await importPreview();
    const pool = readPreviewPool(document);
    expect([...pool.keys()]).toEqual(["dag"]);
    const data = pool.get("dag");
    expect(data.href).toBe("glossary.html#term-dag");
    expect(data.label).toBe("directed acyclic graph");
    const holder = document.createElement("div");
    holder.append(data.html.cloneNode(true));
    expect(holder.querySelector("[id]")).toBeNull();
    expect(holder.textContent).toContain("has no cycle");
  });

  it("leaves the link native and describes it with the short definition", async () => {
    const { link, panel, initDefinitionPreviews } = await setup();
    initDefinitionPreviews(document);
    expect(document.querySelectorAll(".kpress-term-preview")).toHaveLength(1);
    expect(link.getAttribute("href")).toBe("glossary.html#term-dag");
    expect(document.querySelector(".kpress-term-preview-button")).toBeNull();
    const description = document.getElementById(link.getAttribute("aria-describedby"));
    expect(description.textContent).toContain("has no cycle");
    expect(panel.hidden).toBe(true);
    expect(panel.querySelector("a").getAttribute("href")).toBe("glossary.html#term-dag");
    expect(
      document.querySelector('a[data-kpress-term="nope"]').hasAttribute("aria-describedby"),
    ).toBe(false);
  });

  it("opens on hover after a delay and stays open while the pointer is in the panel", async () => {
    const { link, panel, PREVIEW_OPEN_DELAY_MS, PREVIEW_CLOSE_DELAY_MS } = await setup();
    link.dispatchEvent(pointer("pointerenter"));
    expect(panel.hidden).toBe(true);
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    expect(panel.hidden).toBe(false);
    link.dispatchEvent(pointer("pointerleave"));
    panel.dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_CLOSE_DELAY_MS * 2);
    expect(panel.hidden).toBe(false);
    panel.dispatchEvent(pointer("pointerleave"));
    vi.advanceTimersByTime(PREVIEW_CLOSE_DELAY_MS);
    expect(panel.hidden).toBe(true);
  });

  it("does not open for a brief pass or for touch", async () => {
    const { link, panel, PREVIEW_OPEN_DELAY_MS } = await setup();
    link.dispatchEvent(pointer("pointerenter"));
    link.dispatchEvent(pointer("pointerleave"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS * 2);
    expect(panel.hidden).toBe(true);
    link.dispatchEvent(pointer("pointerenter", "touch"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS * 2);
    expect(panel.hidden).toBe(true);
  });

  it("closes on Escape and returns focus to the link from inside the panel", async () => {
    const { link, panel, PREVIEW_OPEN_DELAY_MS } = await setup();
    link.dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    const full = panel.querySelector("a");
    full.focus();
    full.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(panel.hidden).toBe(true);
    expect(document.activeElement).toBe(link);
  });

  it("dismisses a hover preview on Escape without moving focus from another link", async () => {
    const { link, panel, dispose, PREVIEW_OPEN_DELAY_MS } = await setup();
    const outside = document.getElementById("after-link");
    outside.focus();
    link.dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    expect(panel.hidden).toBe(false);
    outside.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    expect(panel.hidden).toBe(true);
    expect(document.activeElement).toBe(outside);
    dispose();
  });

  it("opens on keyboard focus but not when focus is returned to the link", async () => {
    const { link, panel } = await setup();
    vi.spyOn(link, "matches").mockReturnValue(true);
    link.focus();
    expect(panel.hidden).toBe(false);
    panel.querySelector("a").focus();
    panel.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    expect(document.activeElement).toBe(link);
    expect(panel.hidden).toBe(true);
  });

  it("closes on an outside click and when focus moves past it", async () => {
    const { link, panel, PREVIEW_OPEN_DELAY_MS } = await setup();
    const outside = document.getElementById("after-link");
    link.dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    outside.click();
    expect(panel.hidden).toBe(true);

    link.dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    link.dispatchEvent(new FocusEvent("focusout", { relatedTarget: panel.querySelector("a") }));
    expect(panel.hidden).toBe(false);
    panel.dispatchEvent(new FocusEvent("focusout", { relatedTarget: outside }));
    expect(panel.hidden).toBe(true);
  });

  it("typesets preview math with KaTeX on first open", async () => {
    const calls = [];
    globalThis.renderMathInElement = (node) => calls.push(node);
    try {
      const preview = await importPreview();
      document.body.innerHTML = `
        <article class="kpress"><p><a class="kpress-term-link" data-kpress-term="m" href="#term-m">m</a></p>
        <template data-kpress-term-previews><div data-kpress-term-preview="m" data-kpress-term-href="#term-m"
          data-kpress-term-label="m"><span class="kpress-math" data-kpress-math="inline"><span
          class="kpress-math-render" aria-hidden="true">\\(x\\)</span></span></div></template></article>`;
      preview.initDefinitionPreviews(document);
      const link = document.querySelector("a.kpress-term-link");
      link.dispatchEvent(pointer("pointerenter"));
      vi.advanceTimersByTime(preview.PREVIEW_OPEN_DELAY_MS);
      const panel = link.nextElementSibling.querySelector(".kpress-term-preview");
      expect(panel.hidden).toBe(false);
      expect(calls).toHaveLength(1);
      expect(panel.querySelector("[data-kpress-math]").dataset.kpressMathRendered).toBe("true");
      preview.closeDefinitionPreview();
      link.dispatchEvent(pointer("pointerenter"));
      vi.advanceTimersByTime(preview.PREVIEW_OPEN_DELAY_MS);
      expect(calls).toHaveLength(1);
    } finally {
      delete globalThis.renderMathInElement;
    }
  });

  it("disposes everything it added", async () => {
    const { dispose, link, panel, initDefinitionPreviews, PREVIEW_OPEN_DELAY_MS } = await setup();
    link.dispatchEvent(pointer("pointerenter"));
    dispose();
    expect(document.querySelector(".kpress-term-preview-anchor")).toBeNull();
    expect(link.hasAttribute("aria-describedby")).toBe(false);
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    expect(panel.hidden).toBe(true);
    link.dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    expect(panel.hidden).toBe(true);

    const disposeRebind = initDefinitionPreviews(document);
    dispose();
    const reboundPanel = document.querySelector(".kpress-term-preview");
    expect(document.getElementById(link.getAttribute("aria-describedby"))).not.toBeNull();
    link.dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    expect(reboundPanel.hidden).toBe(false);
    disposeRebind();
  });

  it("keeps outside-click dismissal when another root is disposed", async () => {
    const { initDefinitionPreviews, PREVIEW_OPEN_DELAY_MS } = await importPreview();
    document.body.innerHTML = `
      <article><a class="kpress-term-link" data-kpress-term="dag" href="#term-dag">DAG</a>${POOL}</article>
      <article><a class="kpress-term-link" data-kpress-term="dag" href="#term-dag">DAG</a>${POOL}</article>
      <button>Outside</button>`;
    const [first, second] = document.querySelectorAll("article");
    const disposeFirst = initDefinitionPreviews(first);
    const disposeSecond = initDefinitionPreviews(second);
    disposeFirst();

    const panel = second.querySelector(".kpress-term-preview");
    second.querySelector("a").dispatchEvent(pointer("pointerenter"));
    vi.advanceTimersByTime(PREVIEW_OPEN_DELAY_MS);
    expect(panel.hidden).toBe(false);
    document.querySelector("button").click();
    expect(panel.hidden).toBe(true);
    disposeSecond();
  });

  it("uses each document's own default preview pool and link destination", async () => {
    const { initDefinitionPreviews } = await importPreview();
    document.body.innerHTML = `
      <article class="kpress"><a class="kpress-term-link" data-kpress-term="dag"
        href="graphs.html#term-dag">Graph</a>${POOL}</article>
      <article class="kpress"><a class="kpress-term-link" data-kpress-term="dag"
        href="glossary.html#dag">Dag</a>
        <template data-kpress-term-previews><div data-kpress-term-preview="dag"
          data-kpress-term-href="source.html#dag">A sandy hill.</div></template></article>
      <article class="kpress"><a class="kpress-term-link" data-kpress-term="dag"
        href="notes.html#dag">Link without preview</a></article>`;
    const dispose = initDefinitionPreviews(document);
    const [first, second, third] = document.querySelectorAll("article");
    const firstPanel = first.querySelector(".kpress-term-preview");
    const secondPanel = second.querySelector(".kpress-term-preview");

    expect(firstPanel.textContent).toContain("has no cycle");
    expect(firstPanel.querySelector("a").getAttribute("href")).toBe("graphs.html#term-dag");
    expect(secondPanel.textContent).toContain("A sandy hill.");
    expect(secondPanel.querySelector("a").getAttribute("href")).toBe("glossary.html#dag");
    expect(third.querySelector(".kpress-term-preview")).toBeNull();
    dispose();
  });
});
