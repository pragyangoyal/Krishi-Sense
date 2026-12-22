const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  if (!process.env.KRISHI_TEST_URL)
    throw new Error(
      "Start this test via scripts/browser_test.py to use an isolated database.",
    );
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const p = await browser.newPage({ viewport: { width: 1400, height: 970 } });
    p.setDefaultTimeout(5000);
    const errors = [];
    p.on("pageerror", (e) => {
      errors.push(e.message);
      console.log(e.stack);
    });
    const btn = (name) => p.getByRole("button", { name, exact: true });
    const click = (s) => btn(s).click();

    await p.goto(process.env.KRISHI_TEST_URL);
    await p.locator(".chart").waitFor();
    await p.route("**/api/weather?**", (r) => r.abort());
    await click("Get forecast");
    await p.getByRole("alert").waitFor();
    assert.match(await p.locator(".weather").innerText(), /Sample weather/);
    await click("Zone B");
    await p.getByText("Zone B · Available root-zone water (mm)").waitFor();
    await p.setViewportSize({ width: 390, height: 844 });

    await click("Run simulation");
    await p.getByText("Scenario comparison").waitFor();
    await p.getByLabel("Dose (mm)").fill("12");
    await p.getByText("432", { exact: true }).first().waitFor();
    await Promise.all([p.waitForEvent("download"), click("Export run")]);
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    await click("Edit inputs");
    await p.getByLabel("Available water (mm)").fill("555");
    await click("Apply inputs");
    await p.locator("dialog").waitFor();
    await p.getByLabel("Available water (mm)").fill("39");
    await click("Apply inputs");
    await p.getByText(/39 mm available/).waitFor();
    console.log("Mobile lab, selection, dose, validation passed");
    await p.setViewportSize({ width: 1340, height: 960 });
    await click("Sign in");
    await click("New here? Create account");
    const email = "test" + Date.now() + "@example.org";
    const login = async () => {
      await p.getByLabel("Email").fill(email);
      await p.getByLabel("Password").fill("example-only-127");
    };
    await login();
    await click("Create account");
    await click("Add farm");
    await p.getByLabel("Farm name").fill("My mapped farm");
    await p.getByLabel("Crop", { exact: true }).fill("Corn");
    await p.getByLabel("Growth stage").fill("Vegetative");
    await p.getByLabel("Soil").fill("Sand");
    await p.route("https://tile.openstreetmap.org/**", (r) => r.abort());
    await click("Draw boundary");
    await p.locator(".tiles").waitFor();
    for (let [x, y] of [
      [220, 55],
      [430, 65],
      [400, 185],
      [240, 180],
    ])
      await p.locator(".tiles").click({ position: { x, y } });
    await click("Save farm");
    await btn("My mapped farm").waitFor();
    await p.getByLabel("Through date (UTC)").fill("2025-03-27");
    await click("Find and save observation");
    await p.getByText("Mean NDVI 0.333").waitFor();
    await click("Find earlier observation");
    await p.getByText("Mean NDVI 0.550").waitFor();
    await p.getByRole("img", { name: /Saved mean NDVI/ }).waitFor();
    await p.reload();
    await btn("My mapped farm").waitFor();
    await p.getByRole("button", { name: /View map for 2025-03-27/ }).click();
    await p.waitForFunction(
      () => document.querySelector(".ndvi-map img")?.naturalWidth === 2,
    );
    await p.getByText("Mean NDVI 0.333").waitFor();
    await click("Run simulation");
    await click("Save run");
    await p.getByText("Saved in farm history.").waitFor();
    await p
      .getByRole("navigation")
      .getByRole("button", { name: "Overview" })
      .click();
    await p.locator(".leaflet-tooltip").waitFor();
    await p.getByText("Some map tiles unavailable").waitFor();
    await p.reload();
    await btn("My mapped farm").waitFor();
    await click("Edit farm");
    await p.getByLabel("Farm name").fill("Edited Farm");
    await click("Add zone");
    await p.getByLabel("Crop", { exact: true }).fill("Wheat");
    await p.getByLabel("Growth stage").fill("Tillering");
    await p.getByLabel("Soil").fill("Loam");
    await p.getByLabel("Available water (mm)").fill("23");
    await click("Save farm");
    await btn("Edited Farm").waitFor();
    await click("Records");
    await p.locator(".record-link").first().click();
    await p.getByRole("heading", { name: "Saved simulation" }).waitFor();
    await click("Close");
    await click("Farm records");
    await p
      .getByRole("button", { name: /Farm created.*My mapped farm/ })
      .click();
    await p
      .locator("dialog")
      .getByRole("heading", { name: "My mapped farm" })
      .waitFor();
    await click("Close");
    await p
      .getByRole("navigation")
      .getByRole("button", { name: "Overview" })
      .click();
    await p.getByText("23 / 75 mm").click();
    await p
      .getByText(/Selected zone has no boundary|Some map tiles unavailable/)
      .first()
      .waitFor();
    await click("Account");
    await click("Sign out");
    await btn("Green Valley Farm").waitFor();
    await click("Sign in");
    await login();
    await p
      .locator("dialog")
      .getByRole("button", { name: "Sign in", exact: true })
      .click();
    await btn("Edited Farm").waitFor();
    for (let i = 0; i < 4; i++) {
      await click("Run simulation");
      await p
        .getByRole("navigation")
        .getByRole("button", { name: "Overview" })
        .click();
    }
    await click("My farms");
    await click("Delete Edited Farm");
    await click("Delete farm");
    await btn("Delete Edited Farm").waitFor({ state: "hidden" });
    assert.deepEqual(errors, []);
    console.log(
      "Registration, drawing, save, reload, update, logout, login, delete passed",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
