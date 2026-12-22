// Copyright © 2026 Christopher Snow.
// Run from a checkout with Playwright installed, against already-served built courses.
const { chromium, expect } = require("playwright/test");
const assert = require("node:assert/strict");
(async () => {
  assert(process.argv.length > 2, "Pass one or more built course URLs.");
  const browser = await chromium.launch({
    headless: true,
    executablePath:
      process.env.CHROMIUM || process.env.CHROMIUM_PATH || undefined,
  });
  try {
    for (const url of process.argv.slice(2)) {
      const context = await browser.newContext({
        viewport: { width: 390, height: 900 },
        reducedMotion: "reduce",
      });
      try {
        const page = await context.newPage(),
          errors = [];
        page.on("pageerror", (error) => errors.push(error.message));
        await page.goto(url, { waitUntil: "load" });
        const theme = page.getByRole("button", {
          name: /^Switch to (dark|light) theme$/,
        });
        const status = page.locator("#app-status-open,#status-open");
        await expect(theme).toHaveCount(1, { timeout: 45000 });
        await expect(status).toHaveCount(1);
        for (const width of [320, 360, 390, 820, 1440]) {
          await page.setViewportSize({ width, height: 900 });
          // Below 900 px a control shows its icon only; its label stays in the page.
          const labels = width >= 900,
            least = labels ? 48 : 44;
          const shown = async (label) => (await label.boundingBox()).width > 1;
          // One row: every item of the header sits on the home link's line.
          const middles = await page.evaluate(() =>
            [
              ...document.querySelectorAll(
                "header .brand,header button,header a[data-source-link]",
              ),
            ]
              .map((node) => node.getBoundingClientRect())
              .filter((box) => box.width && box.height)
              .map((box) => (box.top + box.bottom) / 2),
          );
          assert(
            Math.max(...middles) - Math.min(...middles) <= 8,
            `the header is one row at ${width} px`,
          );
          for (const target of ["dark", "light"]) {
            if (
              (await theme.getAttribute("aria-label")) ===
              `Switch to ${target} theme`
            )
              await theme.click();
            const action = `Switch to ${target === "dark" ? "light" : "dark"} theme`;
            await expect(theme).toHaveAttribute("aria-label", action);
            await expect(theme).toHaveAttribute("title", action);
            await expect(theme.locator("[data-header-label]")).toHaveText(
              "Theme",
            );
            assert.equal(
              await shown(theme.locator("[data-header-label]")),
              labels,
              "theme label",
            );
            const statusLabel = status.locator("[data-header-label]");
            await expect(statusLabel).toHaveText(/^(Offline|App status)$/);
            assert.equal(await shown(statusLabel), labels, "status label");
            for (const control of [theme, status]) {
              const box = await control.boundingBox();
              assert(
                box && box.width >= least && box.height >= 48,
                "full touch target",
              );
              if (labels) {
                const caption = control.locator("[data-header-label]");
                const captionBox = await caption.boundingBox();
                const iconBox = await control
                  .locator(".lab-header-visual,.header-control-icon")
                  .boundingBox();
                assert(
                  captionBox &&
                    iconBox &&
                    captionBox.x >= iconBox.x + iconBox.width + 7.5,
                  "icon precedes its label with an 8px gap after state changes",
                );
                assert(
                  captionBox.x + captionBox.width <= box.x + box.width + 0.5,
                  "label fits inside its control",
                );
                assert(
                  await caption.evaluate(
                    (node) => parseFloat(getComputedStyle(node).fontSize) >= 14,
                  ),
                  "readable label font",
                );
              }
              await control.focus();
              await page.keyboard.press("Tab");
              await page.keyboard.press("Shift+Tab");
              await expect(control).toBeFocused();
              assert(
                await control.evaluate(
                  (node) => getComputedStyle(node).outlineStyle !== "none",
                ),
                "keyboard focus outline",
              );
              assert(
                (await control.locator("svg:visible").count()) >= 1,
                "bundled visible SVG icon",
              );
            }
            // A course's Source and licences link looks like the controls
            // and stays a link to its block, with its visible text as its name.
            const sources = page.locator("header a[data-source-link]");
            if (await sources.count()) {
              const caption = sources.locator("[data-header-label]");
              await expect(caption).toHaveText("Source and licences");
              await expect(caption).toBeVisible();
              await expect(
                sources.locator('.lab-header-visual [data-symbol="license"]'),
              ).toHaveCount(1);
              assert.equal(await sources.getAttribute("aria-label"), null);
              assert.match(await sources.getAttribute("href"), /#/);
              const box = await sources.boundingBox();
              const cb = await caption.boundingBox();
              const ib = await sources.locator(".lab-header-visual").boundingBox();
              assert(box.width >= 48 && box.height >= 48, "link touch target");
              // Below 360 px the icon may hide. On a phone the text may take two lines.
              if (width >= 360) {
                assert(ib.width === 24 && ib.height === 24, "24px link icon");
                assert(
                  cb.x >= ib.x + ib.width + (width < 640 ? 3.5 : 7.5),
                  "link icon and label gap",
                );
              }
              assert(cb.width > 40, "the link keeps its visible text");
              assert(
                cb.x + cb.width <= box.x + box.width + 0.5,
                "link label fits inside the link",
              );
              await sources.focus();
              assert(
                await sources.evaluate(
                  (node) =>
                    getComputedStyle(node).outlineStyle !== "none" &&
                    getComputedStyle(node).textDecorationLine === "none",
                ),
                "link focus outline, no underline",
              );
            }
            const runner = page.locator(
              "header #code-runner-open,header #runner-open",
            );
            if (await runner.count()) {
              const label = runner.locator(".lab-runner-label");
              const state = runner.locator(".lab-header-badge");
              await expect(label).toHaveText("Code runner");
              assert.equal(await shown(label), labels, "runner label");
              await expect(state).toBeVisible();
              await expect(
                runner.locator('[data-symbol="terminal"]'),
              ).toHaveCount(1);
              const box = await runner.boundingBox();
              const lb = await label.boundingBox(),
                sb = await state.boundingBox();
              const ib = await runner.locator(".lab-runner-icon").boundingBox();
              assert(
                box.width >= least && box.height >= 48,
                "runner touch target",
              );
              assert(ib.width === 24 && ib.height === 24, "24px terminal icon");
              assert(
                !labels || lb.x >= ib.x + ib.width + 7.5,
                "runner icon and label gap",
              );
              assert(
                sb.width === 15 && sb.height === 15 &&
                  Math.abs(sb.x + sb.width - ib.x - ib.width - 5) < 1 &&
                  Math.abs(sb.y + sb.height - ib.y - ib.height - 3) < 1,
                "status badge overlays icon's lower right",
              );
              assert(
                !labels ||
                  lb.x + lb.width <= box.x + box.width + 0.5 &&
                  Math.abs(lb.y + lb.height / 2 - ib.y - ib.height / 2) < 1,
                "single-line runner label fits and aligns",
              );
              const before = await state.getAttribute("data-badge");
              await runner.click();
              const panel = page.locator("#code-runner-dialog,#runner-dialog");
              await expect(panel).toBeVisible();
              await page.keyboard.press("Escape");
              await expect(panel).toBeHidden();
              await expect(runner).toBeFocused();
              await expect(state).toHaveAttribute("data-badge", before);
            }
            assert(
              await page.evaluate(
                () => document.documentElement.scrollWidth <= innerWidth,
              ),
              "no page overflow",
            );
            await status.click();
            const modal = page.locator("#app-status-dialog,#status-dialog");
            await expect(modal).toBeVisible();
            assert(
              await modal.evaluate((node) => node.matches(":modal")),
              "native modal dialog",
            );
            assert(
              !["transparent", "rgba(0, 0, 0, 0)"].includes(
                await modal.evaluate(
                  (node) =>
                    getComputedStyle(node, "::backdrop").backgroundColor,
                ),
              ),
              "visible backdrop",
            );
            await page.keyboard.press("Escape");
            await expect(modal).toBeHidden();
            await expect(status).toBeFocused();
          }
        }
        await theme.click();
        const action = await theme.getAttribute("aria-label");
        await page.reload({ waitUntil: "load" });
        await expect(
          page.getByRole("button", { name: action, exact: true }),
        ).toBeVisible();
        assert.deepEqual(errors, [], "no page script errors");
        console.log(
          "PASS",
          url,
          "one-row header, icons, targets, both themes, widths, keyboard/modal and persistence",
        );
      } finally {
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
