// A screenshot of the test Home Assistant, logged in as its owner.
//
//   NODE_PATH=$(npm root -g) node scripts/test_ha/screenshot.cjs PATH OUT.png \
//       [--click TEXT]... [--width 430] [--height 1100] [--full] [--whole] \
//       [--steady]
//   NODE_PATH=$(npm root -g) node scripts/test_ha/screenshot.cjs --batch PLAN.json
//
// PATH is a frontend path ("/config/devices/device/<id>", "/lovelace/0").
// Each --click clicks the first element showing that exact text, in order,
// which is how a more-info dialog is opened : click the entity's name on its
// device page. Playwright's text locators pierce the frontend's shadow DOM.
// --full captures the whole document rather than the viewport ; leave it off
// when a dialog is open, since the dialog is pinned to the viewport. A device
// page scrolls inside itself, so --full stops at the viewport there : --whole
// grows the viewport until nothing on the page scrolls any more.
// --steady hides what differs between two shots of the same state -- the
// activity log, the history graphs, every "il y a 3 minutes" -- so that two
// images can be compared pixel for pixel.
//
// --batch takes a JSON list of shots, each `{"path", "out"}` with the
// options above as keys (`clicks` a list), and takes them all in one browser.
//
// The frontend reads its session from localStorage, so the owner's tokens
// (written by run.py into TEST_HA_DIR) are put there before the page loads.

const { existsSync, readFileSync } = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..", "..");
const WORK = process.env.TEST_HA_DIR || path.join(ROOT, ".test-ha");
const INSTANCE = path.join(WORK, "instance.json");
const SAVED = existsSync(INSTANCE) ? JSON.parse(readFileSync(INSTANCE, "utf8")) : {};
const BASE = `http://127.0.0.1:${process.env.TEST_HA_PORT || SAVED.ha_port || 8123}`;

const STEADY = `
  ha-relative-time, hui-timestamp-display { visibility: hidden !important; }
  ha-logbook, ha-more-info-logbook, ha-more-info-history,
  state-history-charts { display: none !important; }
`;

function parse(argv) {
  const options = { clicks: [], width: 430, height: 1100 };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--click") options.clicks.push(argv[++i]);
    else if (arg === "--width") options.width = Number(argv[++i]);
    else if (arg === "--height") options.height = Number(argv[++i]);
    else if (arg === "--batch") options.batch = argv[++i];
    else if (arg === "--full") options.full = true;
    else if (arg === "--whole") options.whole = true;
    else if (arg === "--steady") options.steady = true;
    else positional.push(arg);
  }
  [options.path = "/", options.out = "screenshot.png"] = positional;
  return options;
}

// How far the tallest scrolling element of the page overflows, shadow roots
// included : what the viewport lacks to show everything.
function overflow() {
  let most = 0;
  const walk = (root) => {
    for (const element of root.querySelectorAll("*")) {
      const style = getComputedStyle(element);
      if (
        (style.overflowY === "auto" || style.overflowY === "scroll") &&
        element.clientHeight > 0
      ) {
        most = Math.max(most, element.scrollHeight - element.clientHeight);
      }
      if (element.shadowRoot) walk(element.shadowRoot);
    }
  };
  walk(document);
  return Math.max(
    most,
    document.documentElement.scrollHeight - window.innerHeight
  );
}

// The screenshot's own `style` hides what moves, but only while the picture
// is taken : the page was measured with the activity log still in it, one
// row taller or shorter from a run to the next. So the same rules go into
// every shadow root before measuring.
function steady(css) {
  const walk = (root) => {
    if (root !== document && !root.querySelector("style[data-steady]")) {
      const style = document.createElement("style");
      style.dataset.steady = "";
      style.textContent = css;
      root.appendChild(style);
    }
    for (const element of root.querySelectorAll("*")) {
      if (element.shadowRoot) walk(element.shadowRoot);
    }
  };
  walk(document);
}

async function shoot(page, shot) {
  const width = shot.width || 430;
  const height = shot.height || 1100;
  await page.setViewportSize({ width, height });
  await page.goto(BASE + shot.path, { waitUntil: "networkidle" });
  await page.waitForTimeout(2000);

  for (const text of shot.clicks || []) {
    await page.getByText(text, { exact: true }).first().click();
    await page.waitForTimeout(1500);
  }

  if (shot.steady) {
    await page.evaluate(steady, STEADY);
    await page.waitForTimeout(300);
  }

  if (shot.whole) {
    // Twice : a taller viewport lets lazily drawn cards in, which add height.
    for (let pass = 0; pass < 2; pass++) {
      const extra = await page.evaluate(overflow);
      if (extra <= 0) break;
      const size = page.viewportSize();
      await page.setViewportSize({ width, height: size.height + extra });
      await page.waitForTimeout(700);
    }
  }

  await page.screenshot({
    path: shot.out,
    fullPage: Boolean(shot.full),
    animations: shot.steady ? "disabled" : "allow",
    style: shot.steady ? STEADY : undefined,
  });
}

(async () => {
  const options = parse(process.argv.slice(2));
  const shots = options.batch
    ? JSON.parse(readFileSync(options.batch, "utf8"))
    : [options];
  const tokens = JSON.parse(readFileSync(path.join(WORK, "tokens.json"), "utf8"));

  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM || undefined,
    // see docs/decisions.md, *The families are compared before and after*
    args: ["--disable-partial-raster"],
  });
  const page = await browser.newPage({
    locale: "fr-FR",
    timezoneId: "Europe/Paris",
  });

  await page.addInitScript(
    ({ tokens, base }) => {
      localStorage.setItem(
        "hassTokens",
        JSON.stringify({
          ...tokens,
          hassUrl: base,
          clientId: base + "/",
          expires: Date.now() + tokens.expires_in * 1000,
        })
      );
    },
    { tokens, base: BASE }
  );

  for (const shot of shots) await shoot(page, shot);
  await browser.close();
})().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
