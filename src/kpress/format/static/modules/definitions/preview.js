/**
 * KPress definitions module (alpha): term previews.
 *
 * Loaded only on a page whose renderer emitted a preview pool
 * (`template[data-kpress-term-previews]`) for at least one term link. Each
 * `a.kpress-term-link[data-kpress-term]` with a pooled short definition gets a small
 * panel holding that definition and a link to the full entry.
 *
 * The term link stays an ordinary link: clicking, modified clicks, context menus,
 * Back/Forward, print, and no-script reading are untouched.
 *
 * - Pointer hover over the link opens the panel after a short delay; moving into the
 *   panel keeps it open, and leaving both closes it after a short grace period.
 * - Keyboard focus on the link (`:focus-visible`) opens it. The panel follows the link
 *   in the DOM, so Tab moves into its "Full entry" link and Shift+Tab returns.
 * - Escape closes it (and returns focus to the term link from inside the panel); a
 *   click elsewhere or focus moving past it closes it without moving focus.
 * - Touch keeps native link behavior. Screen readers hear the short definition as the
 *   link's description (`aria-describedby`), with or without the panel.
 * - Content comes only from the server's sanitized pool, keyed by the record id the
 *   renderer stamped; a link cannot choose arbitrary content. One panel opens at a time.
 */

import { OVERLAY_VIEWPORT_MARGIN_PX } from "../../js/overlay.js";
import { behaviors } from "../../js/runtime.js";
import { resolveKpressViewport, viewportBounds } from "../../js/viewport.js";

export const DEFINITION_PREVIEW_BEHAVIOR_ID = "definition-preview";
export const PREVIEW_OPEN_DELAY_MS = 250;
export const PREVIEW_CLOSE_DELAY_MS = 300;

const DOCUMENT_SELECTOR = "article.kpress";

/** @typedef {{ html: DocumentFragment, href: string, label: string }} PreviewData */
/** @typedef {{ link: HTMLAnchorElement, panel: HTMLElement, wrapper: HTMLElement }} Preview */

let serial = 0;

/** @type {Preview | null} */
let openPreview = null;

/** @type {{ preview: Preview, timer: ReturnType<typeof setTimeout> } | undefined} */
let pendingChange;

/** Set while focus is being returned to a term link, so the return does not reopen. */
let restoringFocus = false;

function cancelPending() {
  if (pendingChange) {
    clearTimeout(pendingChange.timer);
    pendingChange = undefined;
  }
}

/**
 * Read every preview pool under `root` into a map keyed by record id.
 *
 * @param {ParentNode} root
 * @param {Element | null} [owner] when set, read only pools belonging to that document
 * @returns {Map<string, PreviewData>}
 */
export function readPreviewPool(root, owner) {
  /** @type {Map<string, PreviewData>} */
  const pool = new Map();
  for (const template of root.querySelectorAll("template[data-kpress-term-previews]")) {
    if (!(template instanceof HTMLTemplateElement)) {
      continue;
    }
    if (owner !== undefined && template.closest(DOCUMENT_SELECTOR) !== owner) {
      continue;
    }
    for (const item of template.content.querySelectorAll("[data-kpress-term-preview]")) {
      const id = item.getAttribute("data-kpress-term-preview");
      if (!id || pool.has(id)) {
        continue;
      }
      const html = document.createDocumentFragment();
      for (const child of item.childNodes) {
        html.append(child.cloneNode(true));
      }
      for (const element of html.querySelectorAll("[id]")) {
        element.removeAttribute("id");
      }
      pool.set(id, {
        html,
        href: item.getAttribute("data-kpress-term-href") ?? "",
        label: item.getAttribute("data-kpress-term-label") ?? id,
      });
    }
  }
  return pool;
}

/**
 * Close the open preview, if any.
 *
 * @param {{ restoreFocus?: boolean }} [options]
 */
export function closeDefinitionPreview(options = {}) {
  cancelPending();
  if (!openPreview) {
    return;
  }
  const { link, panel } = openPreview;
  openPreview = null;
  const focusWasInside = panel.contains(document.activeElement);
  panel.hidden = true;
  if (options.restoreFocus && focusWasInside) {
    restoringFocus = true;
    try {
      link.focus();
    } finally {
      restoringFocus = false;
    }
  }
}

/**
 * Place an open panel under the start of its term link, inside the reading viewport.
 *
 * @param {Preview} preview
 */
function placePanel({ link, panel, wrapper }) {
  panel.style.translate = "";
  const linkRect = link.getBoundingClientRect();
  const wrapperRect = wrapper.getBoundingClientRect();
  let shift = linkRect.left - wrapperRect.left;
  panel.style.translate = `${Math.round(shift)}px 0`;
  const bounds = viewportBounds(resolveKpressViewport(panel));
  const rect = panel.getBoundingClientRect();
  const margin = OVERLAY_VIEWPORT_MARGIN_PX;
  if (rect.right > bounds.right - margin) {
    shift += bounds.right - margin - rect.right;
  }
  if (rect.left + (shift - (linkRect.left - wrapperRect.left)) < bounds.left + margin) {
    shift += bounds.left + margin - rect.left;
  }
  panel.style.translate = `${Math.round(shift)}px 0`;
}

/** KaTeX auto-render options, matching katex/katex-init.js. */
const MATH_OPTIONS = {
  delimiters: [
    { left: "\\[", right: "\\]", display: true },
    { left: "\\(", right: "\\)", display: false },
  ],
  throwOnError: false,
  ignoredClasses: ["kpress-math-semantic"],
};

/**
 * Typeset math in a preview the first time it opens. The pool lives in a `<template>`,
 * which the page's KaTeX pass never reaches; until KaTeX is loaded the semantic MathML
 * stays readable, as on the page.
 *
 * @param {HTMLElement} panel
 */
export function typesetPreviewMath(panel) {
  const render = /** @type {((node: Element, options: object) => void) | undefined} */ (
    /** @type {Record<string, unknown>} */ (globalThis).renderMathInElement
  );
  if (typeof render !== "function") {
    return;
  }
  for (const node of panel.querySelectorAll(".kpress-math-render")) {
    const host = node.closest("[data-kpress-math]");
    if (!(host instanceof HTMLElement) || host.dataset.kpressMathRendered === "true") {
      continue;
    }
    try {
      render(node, MATH_OPTIONS);
      host.dataset.kpressMathRendered = "true";
    } catch {
      // The semantic MathML remains readable if enhancement fails.
    }
  }
}

/** @param {Preview} preview */
function openDefinitionPreview(preview) {
  cancelPending();
  if (openPreview && openPreview.panel !== preview.panel) {
    closeDefinitionPreview();
  }
  preview.panel.hidden = false;
  typesetPreviewMath(preview.panel);
  openPreview = preview;
  placePanel(preview);
}

/**
 * @param {Preview} preview
 * @param {() => void} change
 * @param {number} delay
 */
function scheduleChange(preview, change, delay) {
  cancelPending();
  const timer = setTimeout(() => {
    pendingChange = undefined;
    change();
  }, delay);
  pendingChange = { preview, timer };
}

/**
 * @param {HTMLAnchorElement} link
 * @param {PreviewData} data
 * @param {AbortSignal} signal
 * @returns {Preview}
 */
function enhanceLink(link, data, signal) {
  serial += 1;
  const textId = `kpress-term-preview-text-${serial}`;

  const wrapper = document.createElement("span");
  wrapper.className = "kpress-term-preview-anchor kpress-no-print";

  const panel = document.createElement("span");
  panel.className = "kpress-term-preview";
  panel.hidden = true;

  const text = document.createElement("span");
  text.className = "kpress-term-preview-text";
  text.id = textId;
  text.append(data.html.cloneNode(true));

  const actions = document.createElement("span");
  actions.className = "kpress-term-preview-actions";
  const full = document.createElement("a");
  full.href = link.getAttribute("href") ?? data.href;
  full.textContent = "Full entry";
  actions.append(full);
  panel.append(text, actions);
  wrapper.append(panel);
  link.after(wrapper);
  link.setAttribute("aria-describedby", textId);

  /** @type {Preview} */
  const preview = { link, panel, wrapper };
  const options = { signal };

  /** @param {PointerEvent} event */
  const onEnter = (event) => {
    if (event.pointerType === "touch") {
      return;
    }
    if (openPreview?.panel === panel) {
      cancelPending();
    } else {
      scheduleChange(preview, () => openDefinitionPreview(preview), PREVIEW_OPEN_DELAY_MS);
    }
  };
  /** @param {PointerEvent} event */
  const onLeave = (event) => {
    if (event.pointerType === "touch") {
      return;
    }
    if (openPreview?.panel === panel) {
      scheduleChange(preview, () => closeDefinitionPreview(), PREVIEW_CLOSE_DELAY_MS);
    } else {
      cancelPending();
    }
  };
  link.addEventListener("pointerenter", onEnter, options);
  link.addEventListener("pointerleave", onLeave, options);
  panel.addEventListener("pointerenter", onEnter, options);
  panel.addEventListener("pointerleave", onLeave, options);
  const openOnKeyboardFocus = () => {
    if (!restoringFocus && link.matches(":focus-visible")) {
      openDefinitionPreview(preview);
    }
  };
  link.addEventListener("focus", openOnKeyboardFocus, options);
  link.addEventListener("click", () => closeDefinitionPreview(), options);

  /** @param {KeyboardEvent} event */
  const onKeydown = (event) => {
    if (event.key === "Escape" && openPreview?.panel === panel) {
      event.stopPropagation();
      closeDefinitionPreview({ restoreFocus: true });
    }
  };
  link.addEventListener("keydown", onKeydown, options);
  panel.addEventListener("keydown", onKeydown, options);

  /** @param {FocusEvent} event */
  const onFocusOut = (event) => {
    const next = event.relatedTarget;
    if (
      openPreview?.panel === panel &&
      next instanceof Node &&
      !panel.contains(next) &&
      next !== link
    ) {
      closeDefinitionPreview();
    }
  };
  link.addEventListener("focusout", onFocusOut, options);
  panel.addEventListener("focusout", onFocusOut, options);
  // Keyboard navigation can reach the native link before this module binds.
  if (link === document.activeElement) {
    openOnKeyboardFocus();
  }
  return preview;
}

/** @param {MouseEvent} event */
function closeOnOutsideClick(event) {
  if (!openPreview || !(event.target instanceof Node)) {
    return;
  }
  const { link, panel } = openPreview;
  if (!panel.contains(event.target) && !link.contains(event.target)) {
    closeDefinitionPreview();
  }
}

/**
 * Enhance every eligible term link under `root`. Idempotent per link.
 *
 * @param {ParentNode} [root]
 * @returns {() => void} disposer that removes the added panels and listeners
 */
export function initDefinitionPreviews(root = document) {
  /** @type {Map<ParentNode, Map<string, PreviewData>>} */
  const pools = new Map();
  const controller = new AbortController();
  const { signal } = controller;
  /** @type {Preview[]} */
  const added = [];
  for (const link of root.querySelectorAll("a.kpress-term-link[data-kpress-term]")) {
    if (!(link instanceof HTMLAnchorElement) || link.hasAttribute("aria-describedby")) {
      continue;
    }
    const owner = link.closest(DOCUMENT_SELECTOR);
    const scope = owner ?? root;
    let pool = pools.get(scope);
    if (!pool) {
      pool = readPreviewPool(scope, owner);
      pools.set(scope, pool);
    }
    const data = pool.get(link.getAttribute("data-kpress-term") ?? "");
    if (data) {
      added.push(enhanceLink(link, data, signal));
    }
  }
  if (added.length > 0) {
    document.addEventListener("click", (event) => closeOnOutsideClick(event), { signal });
    document.addEventListener(
      "keydown",
      (event) => {
        // Pointer hover can open the panel while focus remains elsewhere on the page.
        if (event.key === "Escape" && openPreview && added.includes(openPreview)) {
          closeDefinitionPreview({ restoreFocus: true });
        }
      },
      { signal },
    );
  }
  return () => {
    if (signal.aborted) {
      return;
    }
    controller.abort();
    for (const preview of added) {
      if (pendingChange?.preview === preview) {
        cancelPending();
      }
      if (openPreview === preview) {
        openPreview = null;
        preview.panel.hidden = true;
      }
      preview.link.removeAttribute("aria-describedby");
      preview.wrapper.remove();
    }
  };
}

behaviors.register(DEFINITION_PREVIEW_BEHAVIOR_ID, {
  bind: (root) => initDefinitionPreviews(/** @type {ParentNode} */ (root)),
});
