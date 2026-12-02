/**
 * KPress devices module (alpha): collapsible devices.
 *
 * Loaded only on a page that renders a folded device (`::: device note- Title` starts
 * closed, `note+` starts open). The server renders every device fully expanded, so the
 * whole text reads without JavaScript, in print, and in PDF. This behavior moves the
 * label's content into a native button that shows and hides the body:
 *
 * - The button carries `aria-expanded` and `aria-controls`; Enter and Space toggle it.
 * - A closed device hides its body with `hidden`; print CSS shows it again.
 * - A label with interactive content stays in its expanded, server-rendered form.
 * - Fragment navigation reveals its destination before the scroll or focus moves.
 * - Teardown restores the server markup, so rebinding is idempotent.
 */

import { behaviors } from "../../js/runtime.js";

export const FOLD_BEHAVIOR_ID = "device-fold";

let serial = 0;

const INTERACTIVE_LABEL_CONTENT = [
  "a[href]",
  "audio[controls]",
  "button",
  "details",
  "embed",
  "iframe",
  "img[usemap]",
  'input:not([type="hidden"])',
  "label",
  "select",
  "summary",
  "textarea",
  "video[controls]",
  "[contenteditable]",
  "[tabindex]",
].join(",");

/** @param {string} hash */
function fragmentTarget(hash) {
  if (hash.length <= 1) {
    return null;
  }
  const raw = hash.slice(1);
  let id = raw;
  try {
    id = decodeURIComponent(raw);
  } catch {
    // A malformed escape can still name a literal ID.
  }
  return document.getElementById(id);
}

/**
 * Make one folded device collapsible.
 *
 * @param {HTMLElement} device
 * @param {WeakMap<HTMLElement, () => void>} [revealers] open callbacks keyed to the body
 * @returns {(() => void) | null} disposer, or null when it cannot be enhanced
 */
export function enhanceFold(device, revealers) {
  const label = device.querySelector(":scope > .kpress-device-label");
  const body = device.querySelector(":scope > .kpress-device-body");
  if (!(label instanceof HTMLElement) || !(body instanceof HTMLElement)) {
    return null;
  }
  if (label.querySelector(INTERACTIVE_LABEL_CONTENT)) {
    return null;
  }
  serial += 1;
  const hadId = body.hasAttribute("id");
  if (!hadId) {
    body.id = `kpress-device-body-${serial}`;
  }
  const button = document.createElement("button");
  button.type = "button";
  button.className = "kpress-device-toggle";
  button.setAttribute("aria-controls", body.id);
  const moved = [...label.childNodes];
  button.append(...moved);
  const chevron = document.createElement("span");
  chevron.className = "kpress-device-chevron";
  chevron.setAttribute("aria-hidden", "true");
  button.append(chevron);
  label.append(button);

  /** @param {boolean} open */
  const set = (open) => {
    button.setAttribute("aria-expanded", String(open));
    body.hidden = !open;
  };
  set(device.getAttribute("data-kpress-device-fold") !== "closed");
  const onClick = () => set(button.getAttribute("aria-expanded") !== "true");
  button.addEventListener("click", onClick);
  revealers?.set(body, () => set(true));

  return () => {
    button.removeEventListener("click", onClick);
    revealers?.delete(body);
    chevron.remove();
    label.append(...button.childNodes);
    button.remove();
    body.hidden = false;
    if (!hadId) {
      body.removeAttribute("id");
    }
  };
}

/**
 * Enhance every folded device under `root`.
 *
 * @param {ParentNode} [root]
 * @returns {() => void} disposer that restores the server markup
 */
export function initDeviceFolds(root = document) {
  /** @type {(() => void)[]} */
  const disposers = [];
  /** @type {WeakMap<HTMLElement, () => void>} */
  const revealers = new WeakMap();
  for (const device of root.querySelectorAll(".kpress-device[data-kpress-device-fold]")) {
    if (device instanceof HTMLElement) {
      const dispose = enhanceFold(device, revealers);
      if (dispose) {
        disposers.push(dispose);
      }
    }
  }

  if (disposers.length === 0) {
    return () => {};
  }

  /** @param {string} hash */
  const revealFragment = (hash) => {
    const destination = fragmentTarget(hash);
    let revealed = false;
    for (let ancestor = destination; ancestor; ancestor = ancestor.parentElement) {
      const reveal = revealers.get(ancestor);
      if (reveal && ancestor.hidden) {
        reveal();
        revealed = true;
      }
    }
    return revealed ? destination : null;
  };

  /** @param {MouseEvent} event */
  const onLink = (event) => {
    if (
      event.defaultPrevented ||
      event.button !== 0 ||
      event.altKey ||
      event.ctrlKey ||
      event.metaKey ||
      event.shiftKey
    ) {
      return;
    }
    const anchor = event.target instanceof Element ? event.target.closest("a[href]") : null;
    if (
      anchor instanceof HTMLAnchorElement &&
      !anchor.hasAttribute("download") &&
      (!anchor.target || anchor.target.toLowerCase() === "_self") &&
      anchor.origin === location.origin &&
      anchor.pathname === location.pathname &&
      anchor.search === location.search
    ) {
      revealFragment(anchor.hash);
    }
  };

  const onPopState = () => revealFragment(location.hash);
  const onHashChange = () => revealFragment(location.hash)?.scrollIntoView();

  // The history behavior handles clicks on window, so reveal during document bubbling.
  // A bare hash change may already have tried to scroll; retry only if it opened a fold.
  document.addEventListener("click", onLink);
  window.addEventListener("popstate", onPopState, true);
  window.addEventListener("hashchange", onHashChange);
  revealFragment(location.hash);

  return () => {
    document.removeEventListener("click", onLink);
    window.removeEventListener("popstate", onPopState, true);
    window.removeEventListener("hashchange", onHashChange);
    for (const dispose of disposers.reverse()) {
      dispose();
    }
  };
}

behaviors.register(FOLD_BEHAVIOR_ID, {
  bind: (root) => initDeviceFolds(/** @type {ParentNode} */ (root)),
});
