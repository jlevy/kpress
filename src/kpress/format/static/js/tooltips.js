import {
  dismissOnEscape,
  dismissOnResize,
  OVERLAY_DEFAULT_GAP_PX,
  OVERLAY_VIEWPORT_MARGIN_PX,
} from "./overlay.js";
import { behaviors } from "./runtime.js";
import {
  isDocumentViewport,
  rectRelativeToViewport,
  resolveKpressViewport,
  viewportBounds,
} from "./viewport.js";

const TOOLTIP_VIEWPORT_MARGIN_PX = OVERLAY_VIEWPORT_MARGIN_PX;
const TOOLTIP_GAP_PX = OVERLAY_DEFAULT_GAP_PX;
export const TOOLTIP_SHOW_DELAY_MS = 500;
const TOOLTIP_HIDE_DELAY_MS = 2500;
const TOOLTIP_WIDE_RIGHT_HIDE_DELAY_MS = 4000;
const TOOLTIP_MOVING_TOWARD_HIDE_DELAY_MS = 500;
const TOOLTIP_MOUSE_TRACK_MARGIN_PX = 20;
const MOBILE_TOOLTIP_BREAKPOINT_PX = 640;
const WIDE_TOOLTIP_BREAKPOINT_PX = 1200;
// Minimum free space to the right of the reading column before a margin
// (wide-right) tooltip is used instead of an adjacent popover.
const MARGIN_TOOLTIP_MIN_WIDTH_PX = 320;
// Per-kind max widths in px, matching the CSS caps (.kpress-tooltip 20rem,
// .kpress-tooltip-footnote 25rem, .kpress-tooltip-wide-right 24rem, at a 16px
// root). The JS must not exceed these — otherwise the tooltip grows to its
// max-content width and runs off the viewport.
const TOOLTIP_MAX_WIDTH_PX = 320;
const FOOTNOTE_TOOLTIP_MAX_WIDTH_PX = 400;
const WIDE_RIGHT_TOOLTIP_MAX_WIDTH_PX = 384;
const WIDE_RIGHT_TOOLTIP_GAP_PX = 16;
const FOOTNOTE_MAX_CHARS = 400;
const INTERNAL_LINK_MAX_CHARS = 1000;

// Placement modes (behavior flags). "auto" is the responsive ladder: a margin
// tooltip beside the reading column on wide screens with room, else an adjacent
// popover, and a bottom bar on narrow screens. "margin"/"inline"/"mobile" force
// or bias a mode. Settings are per-kind, taken from each behavior's config —
// e.g. kpress.behaviors.configure("tooltip", { placement: "margin" }).
const DEFAULT_PLACEMENT = "auto";

/** @type {Map<string, { placement?: string; showDelayMs?: number }>} */
const kindSettings = new Map();

/**
 * @param {string} kind
 * @returns {{ placement?: string; showDelayMs?: number }}
 */
function settingsForKind(kind) {
  return kindSettings.get(kind) || {};
}

const POSITION_CLASSES = [
  "bottom-right",
  "top-right",
  "bottom-left",
  "top-left",
  "bottom",
  "top",
  "left",
  "right",
  "mobile-bottom",
  "wide-right",
];

/** @typedef {{ anchor: HTMLAnchorElement; tooltip: HTMLElement; position: string }} ActiveTooltip */

/** @type {ActiveTooltip | null} */
let activeTooltip = null;
let tooltipHideTimer = 0;
let tooltipShowTimer = 0;

function clearTooltipHideTimer() {
  if (!tooltipHideTimer) {
    return;
  }
  window.clearTimeout(tooltipHideTimer);
  tooltipHideTimer = 0;
}

function clearTooltipShowTimer() {
  if (!tooltipShowTimer) {
    return;
  }
  window.clearTimeout(tooltipShowTimer);
  tooltipShowTimer = 0;
}

/**
 * Fade out and remove a single tooltip element.
 * Removes the visible class, then waits for the CSS transition to end
 * before removing the DOM node. Falls back to immediate removal if the
 * tooltip has no running transition (e.g. already hidden).
 *
 * @param {Element} tooltip
 */
function fadeOutAndRemove(tooltip) {
  if (!tooltip.classList.contains("kpress-tooltip-visible")) {
    tooltip.remove();
    return;
  }
  tooltip.classList.remove("kpress-tooltip-visible");
  const onEnd = () => {
    tooltip.removeEventListener("transitionend", onEnd);
    tooltip.remove();
  };
  tooltip.addEventListener("transitionend", onEnd);
  // Safety: if transitionend never fires (e.g. display:none, no transition),
  // remove after a generous timeout matching the CSS duration.
  window.setTimeout(() => {
    tooltip.removeEventListener("transitionend", onEnd);
    if (tooltip.parentNode) {
      tooltip.remove();
    }
  }, 700);
}

function removeKpressTooltips() {
  clearTooltipHideTimer();
  clearTooltipShowTimer();
  activeTooltip = null;
  for (const tooltip of document.querySelectorAll(".kpress-tooltip")) {
    fadeOutAndRemove(tooltip);
  }
}

function dismissKpressTooltipFromKeyboard() {
  const tooltipState = activeTooltip;
  const restoreFocus =
    tooltipState &&
    document.activeElement instanceof Node &&
    tooltipState.tooltip.contains(document.activeElement);
  removeKpressTooltips();
  if (restoreFocus) {
    focusTooltipAnchorWithoutPreview(tooltipState.anchor);
  }
}

/**
 * @param {string} text
 * @returns {string}
 */
function sanitizeText(text) {
  return text
    .replace(/\s+/g, " ")
    .trim()
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

// The three ways out of the math text face, in the order katex-init.js reads
// them with `closest()` and katex-text-face.css excludes them: an explicit
// `data-kpress-math-text="katex"`, the wrapper's baked font mode, and the
// reader's persisted font set.
const MATH_TEXT_OPT_OUT =
  '[data-kpress-math-text="katex"], [data-kpress-fonts="system"], [data-kpress-font-set="system"]';

/**
 * The math text mode the overlay must be drawn and sized in.
 *
 * A preview carries a CLONE of math KaTeX has already typeset, and the metric
 * tables it was typeset from are one page-global setting (see katex-init.js).
 * But the popover is mounted on the viewport pane or the body, outside every
 * `.kpress`, so the composite family and the `--kpress-katex-size-*` tokens
 * would stop applying and the overlay would draw KaTeX's own faces over boxes
 * measured for the reading face. Resolving the ORIGINATING wrapper's mode and
 * stamping it on the overlay is what keeps the two together: the stylesheets
 * scope on the stamp rather than on where the node happens to sit.
 *
 * @param {Element} anchor the link the preview was opened from
 * @returns {"prose" | "katex"}
 */
function resolvedMathTextFont(anchor) {
  return anchor.closest(".kpress") && !anchor.closest(MATH_TEXT_OPT_OUT) ? "prose" : "katex";
}

/**
 * @param {Element} element
 * @returns {Element}
 */
function cloneTooltipContent(element) {
  const clone = /** @type {Element} */ (element.cloneNode(true));
  for (const backLink of clone.querySelectorAll(
    ".kpress-footnote-backref, .footnote, .reversefootnote",
  )) {
    backLink.remove();
  }
  // Keep fragment and accessibility targets unique in the live document.
  for (const target of clone.querySelectorAll("[id]")) {
    target.removeAttribute("id");
  }
  return clone;
}

/**
 * @param {Element} element
 * @returns {string}
 */
function extractTextContent(element) {
  return (cloneTooltipContent(element).textContent || "").replace(/\s+/g, " ").trim();
}

/**
 * @param {Element} element
 * @returns {string}
 */
function extractHtmlContent(element) {
  return cloneTooltipContent(element).innerHTML || "";
}

/**
 * @param {string} text
 * @param {number} maxLength
 * @returns {string}
 */
function truncateText(text, maxLength) {
  const trimmed = text.replace(/\s+/g, " ").trim();
  if (trimmed.length <= maxLength) {
    return trimmed;
  }
  const truncated = trimmed.slice(0, maxLength);
  const lastSpace = truncated.lastIndexOf(" ");
  if (lastSpace > maxLength * 0.8) {
    return `${truncated.slice(0, lastSpace)}...`;
  }
  return `${truncated}...`;
}

/**
 * @param {Element} element
 * @param {number} maxLength
 * @returns {string}
 */
function truncatedHtmlContent(element, maxLength) {
  const text = extractTextContent(element);
  if (text.length <= maxLength) {
    return extractHtmlContent(element);
  }
  return sanitizeText(truncateText(text, maxLength));
}

/**
 * @param {Element} heading
 * @returns {Element | null}
 */
function firstFollowingParagraph(heading) {
  let next = heading.nextElementSibling;
  while (next && !next.matches("p, h1, h2, h3, h4, h5, h6")) {
    next = next.nextElementSibling;
  }
  return next?.matches("p") ? next : null;
}

/**
 * @param {Element} target
 * @returns {{ html: string; text: string } | null}
 */
function internalTooltipContent(target) {
  if (target.matches("h1, h2, h3, h4, h5, h6")) {
    const headingLevel = Number(target.tagName.slice(1));
    const label = headingLevel <= 2 ? "Section" : "Subsection";
    const headingText = extractTextContent(target);
    let html = `<strong>${label}:</strong> ${sanitizeText(headingText)}`;
    const paragraph = firstFollowingParagraph(target);
    if (paragraph) {
      html += `<br><br>${sanitizeText(truncateText(extractTextContent(paragraph), 150))}`;
    }
    return { html, text: headingText };
  }

  if (target.matches("figure, .kpress-figure, .figure")) {
    const caption = target.querySelector("figcaption, .kpress-figcaption, .caption");
    const text = caption ? extractTextContent(caption) : "Figure";
    return { html: `<strong>Figure:</strong> ${sanitizeText(text)}`, text };
  }

  if (target.matches("table, .kpress-table-wrap, .table-container")) {
    const caption = target.querySelector("caption");
    const firstHeader = target.querySelector("th");
    const text = caption
      ? extractTextContent(caption)
      : firstHeader
        ? extractTextContent(firstHeader)
        : "Table";
    return { html: `<strong>Table:</strong> ${sanitizeText(text)}`, text };
  }

  if (target.matches("pre, .kpress-code, .code-block-wrapper")) {
    const code = target.querySelector("code") || target;
    const firstLine = extractTextContent(code).split("\n")[0] || "Code";
    const text = truncateText(firstLine, 100);
    return { html: `<strong>Code:</strong> <code>${sanitizeText(text)}</code>`, text };
  }

  if (target.matches("details")) {
    const summary = target.querySelector("summary");
    if (!summary) {
      return null;
    }
    const text = extractTextContent(summary);
    return { html: `<strong>Details:</strong> ${sanitizeText(text)}`, text };
  }

  if (target.matches("section, article")) {
    const heading = target.querySelector("h1, h2, h3, h4, h5, h6");
    const paragraph = target.querySelector("p");
    if (heading) {
      const headingText = extractTextContent(heading);
      let html = `<strong>Section:</strong> ${sanitizeText(headingText)}`;
      if (paragraph) {
        html += `<br><br>${sanitizeText(truncateText(extractTextContent(paragraph), 150))}`;
      }
      return { html, text: headingText };
    }
  }

  const text = extractTextContent(target);
  if (!text) {
    return null;
  }
  return { html: sanitizeText(truncateText(text, INTERNAL_LINK_MAX_CHARS)), text };
}

/**
 * @param {HTMLAnchorElement} anchor
 * @param {Element} target
 * @returns {{ html: string; text: string; footnoteId?: string } | null}
 */
function tooltipContentForAnchor(anchor, target) {
  const href = anchor.getAttribute("href") || "";
  const isFootnote =
    href.startsWith("#fn-") || Boolean(anchor.closest(".kpress-footnote-ref, .footnote-ref"));
  if (!isFootnote) {
    return internalTooltipContent(target);
  }

  const footnoteId = href.slice(1);
  const html = truncatedHtmlContent(target, FOOTNOTE_MAX_CHARS);
  return { html, text: extractTextContent(target), footnoteId };
}

/**
 * Resolve the reading column used to place margin (wide-right) tooltips. kpress
 * assembles the document body as `<div class="kpress-prose">`; a margin tooltip
 * floats just to the right of that column. Falls back to the first prose column
 * in the document, then to the legacy `#main-content` id some embedding hosts
 * still use. (The legacy id is why this mode was dead in kpress: kpress emits no
 * `#main-content`, so the old lookup always returned null and every tooltip fell
 * back to an adjacent popover.)
 *
 * @param {Element} trigger
 * @returns {Element | null}
 */
function resolveReadingColumn(trigger) {
  return (
    trigger.closest?.(".kpress-prose") ||
    document.querySelector(".kpress-prose") ||
    document.getElementById("main-content")
  );
}

/**
 * @param {Element} trigger
 * @returns {string}
 */
export function chooseTooltipPosition(trigger) {
  const kind = isFootnoteAnchor(trigger) ? "footnote" : "link";
  const placement = settingsForKind(kind).placement || DEFAULT_PLACEMENT;
  const viewport = resolveKpressViewport(trigger);
  const bounds = viewportBounds(viewport);
  // A narrow viewport always uses the bottom bar; "mobile" forces it everywhere.
  if (placement === "mobile" || bounds.width <= MOBILE_TOOLTIP_BREAKPOINT_PX) {
    return "mobile-bottom";
  }
  if (trigger.closest("table")) {
    return "bottom-right";
  }
  // Margin (wide-right) tooltip beside the reading column: used by the default
  // ("auto") and "margin" modes when there is room; "inline" skips it.
  if (placement === "auto" || placement === "margin") {
    const readingColumn = resolveReadingColumn(trigger);
    if (readingColumn && bounds.width >= WIDE_TOOLTIP_BREAKPOINT_PX) {
      const contentRect = rectRelativeToViewport(readingColumn.getBoundingClientRect(), viewport);
      if (bounds.width - contentRect.right >= MARGIN_TOOLTIP_MIN_WIDTH_PX) {
        return "wide-right";
      }
    }
  }
  const rect = rectRelativeToViewport(trigger.getBoundingClientRect(), viewport);
  return rect.bottom + 220 + TOOLTIP_VIEWPORT_MARGIN_PX <= bounds.height
    ? "bottom-right"
    : "top-right";
}

/**
 * @param {HTMLElement} tooltip
 * @param {string} position
 */
function setPositionClass(tooltip, position) {
  for (const className of POSITION_CLASSES) {
    tooltip.classList.remove(`kpress-tooltip-${className}`);
  }
  tooltip.classList.add(`kpress-tooltip-${position}`);
  tooltip.setAttribute("data-kpress-tooltip-position", position);
}

/**
 * The element a popover is parented to — which is also the coordinate frame the
 * offsets below are written in.
 *
 * A callout goes INSIDE the KPress scroller. An absolutely-positioned child of
 * a scroll container travels with the scrolled content, so the preview keeps
 * its place beside the word that opened it instead of hanging still in the
 * window while the text slides underneath it. (This is the same mechanic the
 * viewport comment in components.css warns about for the TOC toggle and the
 * settings menu — chrome must stay pinned; a callout must not.)
 *
 * The mobile sheet is the deliberate exception: it is a bar across the bottom
 * of the pane, not a callout beside an anchor, so it keeps `position: fixed`
 * on the body and stays put while the document scrolls under it.
 *
 * When the document itself is the scroller there is no pane to append to
 * (`resolveKpressViewport` hands back the scrolling element), so the body
 * carries the popover: the initial containing block plus the page scroll
 * offset is that same page coordinate frame.
 *
 * @param {HTMLElement} viewport
 * @param {string} position
 * @returns {HTMLElement}
 */
function tooltipParent(viewport, position) {
  if (position === "mobile-bottom" || isDocumentViewport(viewport)) {
    return document.body;
  }
  return viewport;
}

/**
 * Scroll offset of the popover's coordinate frame: what a viewport-relative
 * (client-space) position must be shifted by to become a page position.
 *
 * @param {HTMLElement} viewport
 * @returns {{ top: number; left: number }}
 */
function viewportScrollOffset(viewport) {
  if (isDocumentViewport(viewport)) {
    return {
      top: window.pageYOffset || viewport.scrollTop || 0,
      left: window.pageXOffset || viewport.scrollLeft || 0,
    };
  }
  return { top: viewport.scrollTop || 0, left: viewport.scrollLeft || 0 };
}

/**
 * The width a popover has to fit inside: the frame's client box, which excludes
 * the scrollbar gutter that the border-box rect from `viewportBounds` includes.
 *
 * The distinction only started to matter when the popover moved inside the
 * scroller. A box overhanging the right edge used to be a `position: fixed` box
 * hanging off the window, clipped and invisible; the same overhang in the
 * scroller is scrollable width, and puts a horizontal scrollbar under the
 * reader's document.
 *
 * @param {HTMLElement} viewport
 * @param {{ width: number }} bounds
 * @returns {number}
 */
function viewportInnerWidth(viewport, bounds) {
  const box = isDocumentViewport(viewport) ? document.documentElement : viewport;
  return box?.clientWidth || bounds.width;
}

/**
 * Place a popover beside its anchor and parent it to the frame that placement
 * is expressed in (see `tooltipParent`).
 *
 * Every placement is chosen and clamped in viewport-relative coordinates, as
 * the reader sees it. The last step converts: a callout adds the scroller's
 * scroll offset, which turns "10px below the anchor on screen" into the page
 * position that is 10px below the anchor for as long as the popover lives; the
 * mobile sheet keeps window coordinates because it is `position: fixed`.
 *
 * @param {HTMLAnchorElement} anchor
 * @param {HTMLElement} tooltip
 */
export function positionTooltip(anchor, tooltip) {
  const viewport = resolveKpressViewport(anchor);
  const bounds = viewportBounds(viewport);
  const margin = TOOLTIP_VIEWPORT_MARGIN_PX;
  tooltip.style.insetInlineStart = "";
  tooltip.style.insetInlineEnd = "";
  tooltip.style.top = "";
  tooltip.style.bottom = "";
  // Width is set per kind below. Do NOT widen it to the full viewport here — that
  // would override the component's CSS max-width and let the tooltip grow to its
  // max-content width, running off the right edge on medium and small screens.
  tooltip.style.maxWidth = "";

  const position = chooseTooltipPosition(anchor);
  setPositionClass(tooltip, position);
  // Parenting is part of placing: it selects the coordinate frame. Done before
  // the tooltip is measured below, so the measurement happens in the frame the
  // popover will live in (and so a caller may hand this an unmounted element).
  const parent = tooltipParent(viewport, position);
  if (tooltip.parentNode !== parent) {
    parent.append(tooltip);
  }
  if (position === "mobile-bottom") {
    // The bottom bar spans the viewport (minus margins); width comes from the two
    // insets, and the bar legitimately fills the width. These are window
    // coordinates: the sheet is the one placement that stays `position: fixed`
    // on the body, so it holds the bottom of the screen while the page scrolls.
    tooltip.style.maxWidth = `${Math.max(0, bounds.width - margin * 2)}px`;
    tooltip.style.insetInlineStart = `${bounds.left + margin}px`;
    tooltip.style.insetInlineEnd = `${Math.max(0, window.innerWidth - bounds.right + margin)}px`;
    tooltip.style.bottom = `${Math.max(0, window.innerHeight - bounds.bottom) + margin}px`;
    return;
  }

  const rect = rectRelativeToViewport(anchor.getBoundingClientRect(), viewport);
  // The one conversion: viewport-relative (what the reader sees) to page
  // coordinates (what the popover is positioned in, inside the scroller).
  const scroll = viewportScrollOffset(viewport);
  const inner = viewportInnerWidth(viewport, bounds);

  if (position === "wide-right") {
    const readingColumn = resolveReadingColumn(anchor);
    const contentRect = readingColumn
      ? rectRelativeToViewport(readingColumn.getBoundingClientRect(), viewport)
      : null;
    // Reserve the margin tooltip's own width so its right edge never crosses the
    // pane, then cap the width to the room actually left beside the column.
    const maxLeft = Math.max(margin, inner - WIDE_RIGHT_TOOLTIP_MAX_WIDTH_PX - margin);
    const preferredLeft = Math.min(
      (contentRect?.right || rect.right) + WIDE_RIGHT_TOOLTIP_GAP_PX,
      maxLeft,
    );
    tooltip.style.maxWidth = `${Math.min(
      WIDE_RIGHT_TOOLTIP_MAX_WIDTH_PX,
      Math.max(0, inner - preferredLeft - margin),
    )}px`;
    const tooltipRect = tooltip.getBoundingClientRect();
    // That reservation is a content-box cap; the laid-out box is wider by its
    // padding and border, so the final clamp uses the measured box, as the
    // adjacent placement below already did.
    const left = Math.min(
      preferredLeft,
      Math.max(margin, inner - (tooltipRect.width || WIDE_RIGHT_TOOLTIP_MAX_WIDTH_PX) - margin),
    );
    tooltip.style.insetInlineStart = `${scroll.left + left}px`;
    tooltip.style.top = `${
      scroll.top + Math.max(margin, rect.top + rect.height / 2 - (tooltipRect.height || 160) / 2)
    }px`;
    return;
  }

  // Adjacent popover (bottom-right / top-right): cap to the component's max width
  // (shrinking only when the viewport is narrower than that), then clamp the box
  // fully on-screen so neither edge overflows.
  const componentMaxPx = tooltip.classList.contains("kpress-tooltip-footnote")
    ? FOOTNOTE_TOOLTIP_MAX_WIDTH_PX
    : TOOLTIP_MAX_WIDTH_PX;
  tooltip.style.maxWidth = `${Math.min(componentMaxPx, Math.max(0, inner - margin * 2))}px`;
  const tooltipRect = tooltip.getBoundingClientRect();
  const left = Math.min(
    Math.max(margin, rect.left),
    Math.max(margin, inner - (tooltipRect.width || componentMaxPx) - margin),
  );
  tooltip.style.insetInlineStart = `${scroll.left + left}px`;
  tooltip.style.top =
    position === "top-right"
      ? `${scroll.top + Math.max(margin, rect.top - (tooltipRect.height || 160) - TOOLTIP_GAP_PX)}px`
      : `${scroll.top + Math.max(margin, rect.bottom + TOOLTIP_GAP_PX)}px`;
}

/**
 * @param {DOMRect} anchorRect
 * @param {number} mouseX
 * @param {number} mouseY
 * @param {string} position
 * @returns {boolean}
 */
function isMouseMovingTowardTooltip(anchorRect, mouseX, mouseY, position) {
  if (position === "wide-right" || position === "mobile-bottom") {
    return false;
  }
  const xWithinBridge =
    mouseX >= anchorRect.left - TOOLTIP_MOUSE_TRACK_MARGIN_PX &&
    mouseX <= anchorRect.right + TOOLTIP_MOUSE_TRACK_MARGIN_PX;
  if (position.startsWith("bottom")) {
    return mouseY > anchorRect.bottom && xWithinBridge;
  }
  if (position.startsWith("top")) {
    return mouseY < anchorRect.top && xWithinBridge;
  }
  return false;
}

/**
 * @param {ActiveTooltip} tooltipState
 * @param {MouseEvent | null} event
 * @returns {number}
 */
function tooltipHideDelay(tooltipState, event) {
  if (tooltipState.position === "wide-right") {
    return TOOLTIP_WIDE_RIGHT_HIDE_DELAY_MS;
  }
  if (
    event &&
    isMouseMovingTowardTooltip(
      tooltipState.anchor.getBoundingClientRect(),
      event.clientX,
      event.clientY,
      tooltipState.position,
    )
  ) {
    return TOOLTIP_MOVING_TOWARD_HIDE_DELAY_MS;
  }
  return TOOLTIP_HIDE_DELAY_MS;
}

/**
 * @param {ActiveTooltip} tooltipState
 * @param {MouseEvent | null} event
 */
function scheduleTooltipHide(tooltipState, event = null) {
  clearTooltipHideTimer();
  if (
    document.activeElement instanceof Node &&
    tooltipState.tooltip.contains(document.activeElement)
  ) {
    return;
  }
  tooltipHideTimer = window.setTimeout(
    () => {
      tooltipHideTimer = 0;
      if (
        activeTooltip?.tooltip === tooltipState.tooltip &&
        !(
          document.activeElement instanceof Node &&
          tooltipState.tooltip.contains(document.activeElement)
        )
      ) {
        fadeOutAndRemove(tooltipState.tooltip);
        activeTooltip = null;
      }
    },
    tooltipHideDelay(tooltipState, event),
  );
}

/**
 * @param {HTMLAnchorElement} anchor
 */
function showKpressTooltip(anchor) {
  const href = anchor.getAttribute("href");
  if (!href?.startsWith("#") || href.length <= 1) {
    return;
  }

  const target = document.getElementById(decodeURIComponent(href.slice(1)));
  if (!target) {
    return;
  }

  const content = tooltipContentForAnchor(anchor, target);
  if (!content?.text.trim()) {
    return;
  }

  removeKpressTooltips();

  const tooltip = document.createElement("aside");
  // Create WITHOUT kpress-tooltip-visible; the class is added after a rAF
  // double-pump so the CSS transition from opacity:0 to opacity:1 fires.
  tooltip.className = "kpress-tooltip kpress-no-print";
  tooltip.setAttribute("role", "tooltip");
  // Carried, not inherited: the overlay leaves the document's subtree, so the
  // math mode has to travel with it (see resolvedMathTextFont).
  tooltip.setAttribute("data-kpress-math-text", resolvedMathTextFont(anchor));
  if (content.footnoteId) {
    tooltip.classList.add("kpress-tooltip-footnote");
  }
  const tooltipContent = document.createElement("div");
  tooltipContent.className = "kpress-tooltip-content";
  tooltipContent.innerHTML = content.html;
  const closeButton = document.createElement("button");
  closeButton.className = "kpress-tooltip-close";
  closeButton.type = "button";
  closeButton.setAttribute("aria-label", "Close tooltip");
  closeButton.textContent = "×";
  if (content.footnoteId) {
    const controls = document.createElement("div");
    controls.className = "kpress-footnote-nav";
    const jump = document.createElement("a");
    jump.className = "kpress-footnote-nav-link";
    jump.setAttribute("href", href);
    jump.dataset.kpressFootnoteNav = "true";
    jump.setAttribute("aria-label", "Go to footnote");
    jump.title = "Go to footnote";
    jump.textContent = "↓";
    // Tab enters at Close, then continues to the destination and body links.
    controls.append(closeButton, jump);
    tooltip.append(controls, tooltipContent);
  } else {
    tooltip.append(tooltipContent, closeButton);
  }

  closeButton.addEventListener("click", (event) => {
    event.stopPropagation();
    const restoreKeyboardFocus = event.detail === 0;
    removeKpressTooltips();
    if (restoreKeyboardFocus) {
      focusTooltipAnchorWithoutPreview(anchor);
    }
  });
  tooltip.addEventListener("focusin", clearTooltipHideTimer);
  tooltip.addEventListener("focusout", (event) => {
    // Removing a focused tooltip can fire focusout synchronously.
    if (
      activeTooltip?.tooltip !== tooltip ||
      (event.relatedTarget instanceof Node && tooltip.contains(event.relatedTarget))
    ) {
      return;
    }
    removeKpressTooltips();
  });

  tooltip.querySelector("[data-kpress-footnote-nav]")?.addEventListener("click", (event) => {
    event.stopPropagation();
    removeKpressTooltips();
  });

  // A tooltip is never a dead end. A link inside it (e.g. a section link in a
  // footnote's text) is a real link: native navigation runs (suppression above
  // keeps the wiring off it) and the popover dismisses instead of lingering
  // over the destination. Tapping anywhere else on a section-preview tooltip
  // navigates to the previewed target itself — on touch the anchor's own tap
  // only opens the preview, so the preview must complete the journey. These
  // Enter on the trigger still follows the native link. Forward Tab reaches
  // the close control first, so keyboard users can also dismiss the preview
  // without moving to its destination (see wireTooltipAnchor).
  tooltip.addEventListener("click", (event) => {
    const link = event.target instanceof Element ? event.target.closest("a") : null;
    if (link) {
      removeKpressTooltips();
      return;
    }
    if (
      content.footnoteId &&
      tooltip.getAttribute("data-kpress-tooltip-position") === "mobile-bottom"
    ) {
      removeKpressTooltips();
      return;
    }
    if (!content.footnoteId) {
      removeKpressTooltips();
      window.location.hash = href;
    }
  });

  // positionTooltip mounts the popover as part of placing it: a callout goes
  // inside the scroller, in page coordinates; the mobile sheet goes on the body.
  positionTooltip(anchor, tooltip);

  // Apply mobile-bottom specific inline styles (section 3.34).
  const position = tooltip.getAttribute("data-kpress-tooltip-position") || "bottom-right";
  if (position === "mobile-bottom") {
    tooltip.style.padding = "0.75rem 1rem";
    tooltip.style.boxShadow = "0 -4px 12px rgba(0,0,0,0.15)";
  }

  activeTooltip = {
    anchor,
    tooltip,
    position,
  };
  tooltip.addEventListener("mouseenter", clearTooltipHideTimer);
  tooltip.addEventListener("mouseleave", () => {
    if (activeTooltip?.tooltip === tooltip) {
      scheduleTooltipHide(activeTooltip);
    }
  });

  // Double requestAnimationFrame pump: the first rAF fires after the browser
  // has committed the "hidden" layout; the second fires in the next frame, at
  // which point adding the visible class triggers the CSS transition.
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      if (activeTooltip?.tooltip === tooltip) {
        tooltip.classList.add("kpress-tooltip-visible");
      }
    });
  });
}

// Tooltips are suppressed inside the table of contents (the TOC already shows
// each heading's text, so a preview just repeats it and is distracting), inside
// site chrome (the document header and any host header/footer), inside an open
// tooltip itself (a link tapped in a footnote popover must NAVIGATE — stacking
// a second preview over the first traps the reader, most visibly on touch,
// where the wiring's preventDefault would swallow the tap), on footnote return
// links, and on anything marked `data-kpress-no-tooltip` (on the link or an
// ancestor).
const TOOLTIP_SUPPRESS_SELECTOR =
  ".kpress-toc, .kpress-doc-header, .kpress-site-header, .kpress-site-footer, .kpress-tooltip, .kpress-footnote-backref, [data-kpress-no-tooltip]";

// Restoring focus after keyboard dismissal must not immediately reopen the
// tooltip through the trigger's focus listener.
const tooltipFocusSuppression = new WeakSet();

/** @param {HTMLAnchorElement} anchor */
function focusTooltipAnchorWithoutPreview(anchor) {
  tooltipFocusSuppression.add(anchor);
  anchor.focus({ preventScroll: true });
}

/** @param {MouseEvent} event */
function suppressReturnPreview(event) {
  if (
    event.defaultPrevented ||
    event.button !== 0 ||
    event.metaKey ||
    event.ctrlKey ||
    event.shiftKey ||
    event.altKey ||
    !(event.target instanceof Element)
  ) {
    return;
  }
  const backlink = event.target.closest("a.kpress-footnote-backref");
  const href = backlink?.getAttribute("href");
  if (!href?.startsWith("#")) {
    return;
  }
  const reference = document.getElementById(href.slice(1));
  if (reference instanceof HTMLAnchorElement && isFootnoteAnchor(reference)) {
    // Fragment navigation can focus the reference before scrolling to it.
    // Suppress that focus preview without intercepting navigation.
    tooltipFocusSuppression.add(reference);
    window.setTimeout(() => tooltipFocusSuppression.delete(reference), 0);
  }
}

/**
 * @param {Element} anchor
 * @returns {boolean}
 */
function isTooltipSuppressed(anchor) {
  return Boolean(anchor.closest(TOOLTIP_SUPPRESS_SELECTOR));
}

/**
 * @param {Element} anchor
 * @returns {anchor is HTMLAnchorElement}
 */
function isHashAnchor(anchor) {
  return (
    anchor instanceof HTMLAnchorElement &&
    Boolean(anchor.getAttribute("href")?.startsWith("#")) &&
    !isTooltipSuppressed(anchor)
  );
}

/**
 * Wire one hash anchor for tooltip behavior. Idempotent: an anchor is wired at
 * most once, so re-running init or the MutationObserver re-seeing an anchor is
 * a no-op.
 *
 * @param {Element} anchor
 */
function wireTooltipAnchor(anchor) {
  if (!isHashAnchor(anchor)) {
    return;
  }
  const href = anchor.getAttribute("href") || "";
  if (href === "#") {
    return;
  }
  const bound = /** @type {{ __kpressTooltipBound?: boolean }} */ (anchor);
  if (bound.__kpressTooltipBound) {
    return;
  }
  bound.__kpressTooltipBound = true;
  const isFootnote = href.startsWith("#fn-") || Boolean(anchor.closest(".kpress-footnote-ref"));
  if (isFootnote) {
    anchor.addEventListener("click", (event) => {
      // Pointer clicks open the preview instead of jumping — but only
      // pointer clicks. A keyboard activation (Enter fires a click with
      // detail 0) keeps native navigation to the in-document footnote. Tab
      // reaches the preview's close control when dismissal is preferred.
      if (event.detail === 0) {
        removeKpressTooltips();
        return;
      }
      event.preventDefault();
    });
    anchor.addEventListener("touchend", (event) => {
      event.preventDefault();
    });
  }
  anchor.addEventListener("mouseenter", () => {
    clearTooltipShowTimer();
    const showDelay = settingsForKind(isFootnote ? "footnote" : "link").showDelayMs;
    tooltipShowTimer = window.setTimeout(
      () => {
        tooltipShowTimer = 0;
        showKpressTooltip(anchor);
      },
      typeof showDelay === "number" ? showDelay : TOOLTIP_SHOW_DELAY_MS,
    );
  });
  anchor.addEventListener("focus", () => {
    if (tooltipFocusSuppression.delete(anchor)) {
      return;
    }
    showKpressTooltip(anchor);
  });
  anchor.addEventListener("keydown", (event) => {
    if (event.key !== "Tab" || event.shiftKey || activeTooltip?.anchor !== anchor) {
      return;
    }
    const closeButton = activeTooltip.tooltip.querySelector(".kpress-tooltip-close");
    if (!(closeButton instanceof HTMLElement)) {
      return;
    }
    event.preventDefault();
    clearTooltipHideTimer();
    closeButton.focus();
  });
  anchor.addEventListener(
    "touchstart",
    (event) => {
      event.preventDefault();
      if (activeTooltip?.anchor === anchor) {
        removeKpressTooltips();
        return;
      }
      showKpressTooltip(anchor);
    },
    { passive: false },
  );
  anchor.addEventListener("mouseleave", (event) => {
    clearTooltipShowTimer();
    if (activeTooltip?.anchor === anchor) {
      scheduleTooltipHide(activeTooltip, event);
    }
  });
  anchor.addEventListener("blur", (event) => {
    if (
      event.relatedTarget instanceof Node &&
      activeTooltip?.tooltip.contains(event.relatedTarget)
    ) {
      return;
    }
    removeKpressTooltips();
  });
}

/**
 * @param {Element} anchor
 * @returns {boolean}
 */
function isFootnoteAnchor(anchor) {
  const href = anchor.getAttribute("href") || "";
  return href.startsWith("#fn-") || Boolean(anchor.closest(".kpress-footnote-ref"));
}

/**
 * Anchor kinds with built-in wiring currently active. The shared
 * MutationObserver (started by the first active bind) auto-wires only these
 * kinds; a bind's disposer removes its kinds again, so after an override the
 * built-in leaves late anchors of that kind entirely to the host's binding.
 *
 * @type {Set<string>}
 */
const activeTooltipKinds = new Set();

/** @type {MutationObserver | null} */
let anchorObserver = null;

let tooltipGlobalsBound = false;

/**
 * @param {Element} anchor
 */
function wireObservedAnchor(anchor) {
  const kind = isFootnoteAnchor(anchor) ? "footnote" : "link";
  if (activeTooltipKinds.has(kind)) {
    wireTooltipAnchor(anchor);
  }
}

/**
 * Start the shared late-anchor observer (embedding host apps inject the
 * document fragment after load, so anchors appear later). Started lazily by
 * the first active kind; disconnected again when no kind is active.
 */
function ensureAnchorObserver() {
  if (
    anchorObserver ||
    typeof MutationObserver === "undefined" ||
    typeof document === "undefined" ||
    !document.body
  ) {
    return;
  }
  anchorObserver = new MutationObserver((records) => {
    for (const record of records) {
      for (const node of record.addedNodes) {
        if (!(node instanceof Element)) {
          continue;
        }
        if (node.matches('a[href^="#"]')) {
          wireObservedAnchor(node);
        }
        for (const nested of node.querySelectorAll('a[href^="#"]')) {
          wireObservedAnchor(nested);
        }
      }
    }
  });
  anchorObserver.observe(document.body, { childList: true, subtree: true });
}

/**
 * Deactivate built-in auto-wiring for the given kinds (already-wired anchors
 * keep their listeners; late anchors of these kinds are left to whatever
 * binding replaced the built-in).
 *
 * @param {string[]} kinds
 */
function releaseTooltipKinds(kinds) {
  for (const kind of kinds) {
    activeTooltipKinds.delete(kind);
  }
  if (activeTooltipKinds.size === 0 && anchorObserver) {
    anchorObserver.disconnect();
    anchorObserver = null;
  }
}

/**
 * Wire every hash anchor under `root` for tooltips and register the global
 * dismiss handlers once. Anchor wiring is idempotent, so a host that re-mounts
 * a document can call this repeatedly without leaking listeners.
 *
 * @param {ParentNode} [root]
 * @returns {() => void} disposer that deactivates late-anchor wiring for the
 *   kinds this call activated
 */
export function initKpressTooltips(
  root = document,
  config = /** @type {Record<string, unknown>} */ ({}),
) {
  if (!tooltipGlobalsBound) {
    tooltipGlobalsBound = true;
    dismissOnEscape(dismissKpressTooltipFromKeyboard);
    dismissOnResize(removeKpressTooltips);
    document.addEventListener("click", suppressReturnPreview, { capture: true });
    document.addEventListener("pointerdown", (event) => {
      if (!activeTooltip || !(event.target instanceof Node)) {
        return;
      }
      if (
        activeTooltip.tooltip.contains(event.target) ||
        activeTooltip.anchor.contains(event.target)
      ) {
        return;
      }
      removeKpressTooltips();
    });
  }
  const only = typeof config.only === "string" ? config.only : null;
  const kinds = only ? [only] : ["link", "footnote"];
  /** @type {{ placement?: string; showDelayMs?: number }} */
  const settings = {};
  if (typeof config.placement === "string") {
    settings.placement = config.placement;
  }
  if (typeof config.showDelayMs === "number") {
    settings.showDelayMs = config.showDelayMs;
  }
  for (const kind of kinds) {
    activeTooltipKinds.add(kind);
    kindSettings.set(kind, { ...kindSettings.get(kind), ...settings });
  }
  ensureAnchorObserver();
  for (const anchor of root.querySelectorAll('a[href^="#"]')) {
    const kind = isFootnoteAnchor(anchor) ? "footnote" : "link";
    if (only && kind !== only) {
      continue;
    }
    wireTooltipAnchor(anchor);
  }
  return () => releaseTooltipKinds(kinds);
}

// Two registered behaviors over disjoint anchor kinds: hover previews for
// internal links, and footnote previews. Overriding one id leaves the other's
// markup handling untouched (see kpress-design.md, behaviors); each bind
// returns a disposer, so an override (pre- or post-ready) detaches built-in
// handling for that kind's late anchors too.
behaviors.register("tooltip", {
  bind: (root, config) => initKpressTooltips(root, { ...config, only: "link" }),
});
behaviors.register("footnote-preview", {
  bind: (root, config) => initKpressTooltips(root, { ...config, only: "footnote" }),
});
