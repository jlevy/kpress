// Synchronize settings between the guide and its open, same-origin samples.
const isSample = globalThis.parent !== globalThis;

globalThis.addEventListener("storage", ({ key }) => {
  const { theme, storage } = globalThis.kpress;
  if (key === "kpress.theme") {
    theme.set(storage.get(key) ?? "system");
  } else if (isSample && (key === "kpress.proseFont" || key === "kpress.fontSet")) {
    // Rebuild font-dependent math with the saved face before painting the sample.
    globalThis.location.reload();
  }
});
