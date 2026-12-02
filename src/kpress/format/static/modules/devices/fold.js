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
 * - Teardown restores the server markup, so rebinding is idempotent.
 */

import { behaviors } from "../../js/runtime.js";

export const FOLD_BEHAVIOR_ID = "device-fold";

let serial = 0;

/**
 * Make one folded device collapsible.
 *
 * @param {HTMLElement} device
 * @returns {(() => void) | null} disposer, or null when the device has no label/body
 */
export function enhanceFold(device) {
  const label = device.querySelector(":scope > .kpress-device-label");
  const body = device.querySelector(":scope > .kpress-device-body");
  if (!(label instanceof HTMLElement) || !(body instanceof HTMLElement)) {
    return null;
  }
  if (label.querySelector(":scope > .kpress-device-toggle")) {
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

  return () => {
    button.removeEventListener("click", onClick);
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
  for (const device of root.querySelectorAll(".kpress-device[data-kpress-device-fold]")) {
    if (device instanceof HTMLElement) {
      const dispose = enhanceFold(device);
      if (dispose) {
        disposers.push(dispose);
      }
    }
  }
  return () => {
    for (const dispose of disposers.reverse()) {
      dispose();
    }
  };
}

behaviors.register(FOLD_BEHAVIOR_ID, {
  bind: (root) => initDeviceFolds(/** @type {ParentNode} */ (root)),
});
