import { beforeEach, describe, expect, it } from "vitest";

let importCounter = 0;

async function importModule(relativePath) {
  importCounter += 1;
  const moduleUrl = new URL(
    `../../src/kpress/format/static/modules/devices/${relativePath}`,
    import.meta.url,
  );
  return import(`${moduleUrl.href}?test=${importCounter}`);
}

function page() {
  document.body.innerHTML = `
    <article class="kpress">
      <aside class="kpress-device" data-kpress-device="note" data-kpress-device-fold="closed">
        <p class="kpress-device-label"><span class="kpress-device-kind">Note</span><span
          class="kpress-device-separator">: </span><span class="kpress-device-title">Details</span></p>
        <div class="kpress-device-body"><p>Body.</p></div>
      </aside>
      <div class="kpress-device" data-kpress-device="tip" data-kpress-device-fold="open">
        <p class="kpress-device-label"><span class="kpress-device-kind">Tip</span></p>
        <div class="kpress-device-body" id="authored"><p>Open.</p></div>
      </div>
      <div class="kpress-device" data-kpress-device="warning">
        <p class="kpress-device-label"><span class="kpress-device-kind">Warning</span></p>
        <div class="kpress-device-body"><p>Never folds.</p></div>
      </div>
    </article>`;
}

beforeEach(() => {
  document.body.innerHTML = "";
});

describe("device folds", () => {
  it("moves the label into a button and hides a closed body", async () => {
    const { initDeviceFolds } = await importModule("fold.js");
    page();
    initDeviceFolds(document);
    const [closed, open, plain] = document.querySelectorAll(".kpress-device");
    const button = closed.querySelector(".kpress-device-toggle");
    const body = closed.querySelector(".kpress-device-body");
    expect(button.textContent).toContain("Note: Details");
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(button.getAttribute("aria-controls")).toBe(body.id);
    expect(body.hidden).toBe(true);
    expect(open.querySelector(".kpress-device-toggle").getAttribute("aria-expanded")).toBe("true");
    expect(open.querySelector(".kpress-device-body").id).toBe("authored");
    expect(plain.querySelector(".kpress-device-toggle")).toBeNull();
    button.click();
    expect(body.hidden).toBe(false);
    expect(button.getAttribute("aria-expanded")).toBe("true");
    button.click();
    expect(body.hidden).toBe(true);
  });

  it("is idempotent and restores the server markup on dispose", async () => {
    const { initDeviceFolds } = await importModule("fold.js");
    page();
    const before = document.body.innerHTML;
    const dispose = initDeviceFolds(document);
    initDeviceFolds(document);
    expect(document.querySelectorAll(".kpress-device-toggle")).toHaveLength(2);
    dispose();
    expect(document.querySelectorAll(".kpress-device-toggle")).toHaveLength(0);
    expect(document.body.innerHTML.replace(/\s+/g, " ")).toBe(before.replace(/\s+/g, " "));
  });

  it("leaves a linked title usable and its body expanded", async () => {
    const { initDeviceFolds } = await importModule("fold.js");
    page();
    const device = document.querySelector('[data-kpress-device-fold="closed"]');
    const title = device.querySelector(".kpress-device-title");
    title.innerHTML = '<a href="#authored">Details</a>';
    const linkedTitle = title.firstElementChild;

    initDeviceFolds(document);

    expect(linkedTitle.closest("button")).toBeNull();
    expect(linkedTitle.getAttribute("href")).toBe("#authored");
    expect(device.querySelector(".kpress-device-body").hidden).toBe(false);
  });

  it("reveals an anchored heading on arrival and before same-page link navigation", async () => {
    const { initDeviceFolds } = await importModule("fold.js");
    page();
    const device = document.querySelector('[data-kpress-device-fold="closed"]');
    const body = device.querySelector(".kpress-device-body");
    body.innerHTML = '<h2 id="fold-details">Details</h2>';
    const link = document.createElement("a");
    link.href = "#fold-details";
    document.body.prepend(link);
    const originalUrl = location.href;
    history.replaceState(null, "", "#fold-details");
    const dispose = initDeviceFolds(document);
    try {
      expect(body.hidden).toBe(false);
      const button = device.querySelector("button");
      button.click();
      expect(body.hidden).toBe(true);

      // History listens at the end of bubbling and may use pushState instead of the
      // native fragment action. The fold has to be open before either path scrolls.
      let openAtNavigation;
      window.addEventListener(
        "click",
        (event) => {
          openAtNavigation = !body.hidden && !event.defaultPrevented;
          event.preventDefault();
        },
        { once: true },
      );
      link.click();
      expect(openAtNavigation).toBe(true);
      expect(button.getAttribute("aria-expanded")).toBe("true");
    } finally {
      dispose();
      history.replaceState(null, "", originalUrl);
    }
  });
});
