import { test } from "node:test";
import assert from "node:assert/strict";
import { demoWeek, demo, payload, pct, area } from "../src/domain";
test("Sample dates are consecutive across a year boundary", () => {
  const days = demoWeek(new Date(2026, 11, 30, 23)).days;
  assert.equal(days.length, 7);
  assert.equal(days[0].date, "2026-12-30");
  assert.equal(days[6].date, "2027-01-05");
});
test("Only numerical zone inputs and the selected week reach the public model", () => {
  const days = demoWeek().days;
  const z = demo.zones[0];
  assert.equal(pct(z), 32);
  assert.equal(area(demo), 10.5);
  assert.deepEqual(payload(z, days, 17, 4), {
    area_ha: 4.2,
    capacity_mm: 75,
    water_mm: 24,
    kc: 1.1,
    days,
    dose_mm: 17,
    delay_days: 4,
  });
});
