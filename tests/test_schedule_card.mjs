/*
 * What the schedule card does to a day when somebody edits its slots.
 *
 * Run by hand -- `node --test tests/test_schedule_card.mjs` -- since CI has
 * no javascript job. The rest of the suite is python.
 */

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  nowInWeek,
  addPeriod,
  addSlot,
  checkRanges,
  escapeHtml,
  inChargeAt,
  inPeriod,
  writePeriod,
  writeSlot,
} from "../custom_components/cozytouch_cloud/www/cozytouch-schedule-card.js";

const DAY = [
  { time: "00:00", temperature: 17 },
  { time: "07:30", temperature: 21 },
  { time: "22:00", temperature: 17 },
];

test("a setpoint holds until the next slot takes over", () => {
  assert.equal(inChargeAt(DAY, 0), 17);
  assert.equal(inChargeAt(DAY, 7 * 60), 17);
  assert.equal(inChargeAt(DAY, 7 * 60 + 30), 21);
  assert.equal(inChargeAt(DAY, 23 * 60), 17);
});

test("nothing is in charge before the first slot", () => {
  assert.equal(inChargeAt([{ time: "06:00", temperature: 19 }], 0), null);
});

test("before the first slot, the previous day's last one holds", () => {
  // The Cozytouch app writes days starting at 00:15 or 05:00 (#210).
  assert.equal(inChargeAt([{ time: "06:00", temperature: 19 }], 0, 17), 17);
  assert.equal(inChargeAt([{ time: "06:00", temperature: 19 }], 360, 17), 19);
});

test("a slot keeps its temperature when it is moved", () => {
  assert.deepEqual(writeSlot(DAY, 1, { time: "06:15" }), [
    { time: "00:00", temperature: 17 },
    { time: "06:15", temperature: 21 },
    { time: "22:00", temperature: 17 },
  ]);
});

test("moving a slot past the next one re-sorts the day", () => {
  assert.deepEqual(writeSlot(DAY, 1, { time: "23:00" }), [
    { time: "00:00", temperature: 17 },
    { time: "22:00", temperature: 17 },
    { time: "23:00", temperature: 21 },
  ]);
});

test("a slot keeps its time when its setpoint changes", () => {
  assert.deepEqual(writeSlot(DAY, 2, { temperature: 18.5 })[2], {
    time: "22:00",
    temperature: 18.5,
  });
});

test("dropping a slot leaves the rest alone", () => {
  assert.deepEqual(writeSlot(DAY, 1, null), [
    { time: "00:00", temperature: 17 },
    { time: "22:00", temperature: 17 },
  ]);
});

test("a day need not start at 00:00", () => {
  assert.deepEqual(writeSlot(DAY, 0, null), [
    { time: "07:30", temperature: 21 },
    { time: "22:00", temperature: 17 },
  ]);
  assert.equal(writeSlot(DAY, 0, { time: "01:00" })[0].time, "01:00");
});

test("a day that starts later can still be edited (#210)", () => {
  const app = [
    { time: "05:00", temperature: 20.5 },
    { time: "21:00", temperature: 17 },
  ];
  assert.equal(writeSlot(app, 0, { temperature: 21.5 })[0].temperature, 21.5);
});

test("a day keeps at least one slot", () => {
  assert.throws(() => writeSlot([{ time: "05:00", temperature: 19 }], 0, null), {
    code: "empty",
  });
});

test("two slots cannot start at the same time", () => {
  assert.throws(() => writeSlot(DAY, 2, { time: "07:30" }), {
    code: "duplicate",
  });
});

test("a new slot lands mid-way through the longest empty stretch", () => {
  // 07:30 to 22:00 is the widest gap ; its middle is 14:45, rounded to the
  // half hour, and it holds what was already in charge there.
  assert.deepEqual(addSlot(DAY)[2], { time: "15:00", temperature: 21 });
});

test("a new slot after the last one still lands inside the day", () => {
  const evening = [{ time: "00:00", temperature: 19 }];
  const [, added] = addSlot(evening);
  assert.equal(added.time, "12:00");
  assert.equal(added.temperature, 19);
});

test("a new slot can land in a morning carried over from the day before", () => {
  // 00:00 to 10:00 is the widest gap, held at 17 from the night before.
  const late = [
    { time: "10:00", temperature: 21 },
    { time: "14:00", temperature: 17 },
  ];
  assert.deepEqual(addSlot(late, 17)[0], { time: "05:00", temperature: 17 });
});

test("without anything carried, the morning is not offered", () => {
  const late = [
    { time: "10:00", temperature: 21 },
    { time: "14:00", temperature: 17 },
  ];
  assert.equal(addSlot(late)[2].time, "19:00");
});

test("a day refuses an eleventh slot", () => {
  const full = Array.from({ length: 10 }, (_, index) => ({
    time: `${String(index * 2).padStart(2, "0")}:00`,
    temperature: 20,
  }));
  assert.throws(() => addSlot(full), { code: "full" });
});

test("editing leaves the original untouched", () => {
  const before = JSON.stringify(DAY);
  writeSlot(DAY, 1, { time: "09:00" });
  addSlot(DAY);
  assert.equal(JSON.stringify(DAY), before);
});

test("the week's now is a Monday-first day and a minute of it", () => {
  // A Sunday, since that is the index getDay() puts first and DAYS last.
  assert.deepEqual(nowInWeek(new Date(2026, 8, 13, 7, 5)), {
    day: "sunday",
    minute: 425,
  });
  assert.equal(nowInWeek(new Date(2026, 8, 14, 0, 0)).day, "monday");
});

test("the setpoint in charge is the last slot before the minute", () => {
  assert.equal(inChargeAt(DAY, nowInWeek(new Date(2026, 8, 14, 0, 30)).minute),
    DAY[0].temperature);
});


// --- comfort periods, the Alfea's program (#229) -------------------------

const ALFEA_DAY = [{ start: "06:00", end: "22:00" }];

test("inside a period is comfort, outside is eco", () => {
  assert.equal(inPeriod(ALFEA_DAY, 5 * 60 + 59), false);
  assert.equal(inPeriod(ALFEA_DAY, 6 * 60), true);
  assert.equal(inPeriod(ALFEA_DAY, 22 * 60), false);
});

test("a period ending at 00:00 runs to midnight", () => {
  assert.equal(inPeriod([{ start: "20:00", end: "00:00" }], 23 * 60 + 59), true);
});

// --- editing a zone's comfort periods (Overkiz) ----------------------------

const ZONE_DAY = [
  { start: "06:00", end: "08:30" },
  { start: "17:00", end: "22:00" },
];

test("moving a period's end leaves the others alone", () => {
  assert.deepEqual(writePeriod(ZONE_DAY, 0, { end: "09:00" }), [
    { start: "06:00", end: "09:00" },
    { start: "17:00", end: "22:00" },
  ]);
});

test("periods are kept in order of their start", () => {
  const moved = writePeriod(ZONE_DAY, 1, { start: "01:00", end: "02:00" });
  assert.deepEqual(moved.map((period) => period.start), ["01:00", "06:00"]);
});

test("a period cannot end before it starts", () => {
  assert.throws(() => writePeriod(ZONE_DAY, 0, { end: "05:00" }), {
    code: "order",
  });
});

test("a period may run to midnight, written 00:00", () => {
  assert.equal(writePeriod(ZONE_DAY, 1, { end: "00:00" })[1].end, "00:00");
});

test("a period from 00:00 to 00:00 is refused, the device reads it as unused", () => {
  assert.throws(() => writePeriod(ZONE_DAY, 0, { start: "00:00", end: "00:00" }), {
    code: "order",
  });
});

test("two periods cannot overlap", () => {
  assert.throws(() => writePeriod(ZONE_DAY, 1, { start: "08:00" }), {
    code: "overlap",
  });
});

test("the last period can go, which is eco all day", () => {
  assert.deepEqual(writePeriod([ZONE_DAY[0]], 0, null), []);
});

test("a new period lands inside the longest stretch of eco", () => {
  const added = addPeriod(ZONE_DAY);
  assert.equal(added.length, 3);
  assert.deepEqual(added[1], { start: "10:30", end: "15:00" });
});

test("a day with no period gets one in the middle of the day", () => {
  assert.deepEqual(addPeriod([]), [{ start: "06:00", end: "18:00" }]);
});

test("a day refuses a fourth period", () => {
  const full = addPeriod(ZONE_DAY);
  assert.throws(() => addPeriod(full), { code: "periodsFull" });
});

test("a day in comfort from end to end has no room for another period", () => {
  const whole = [
    { start: "00:00", end: "12:00" },
    { start: "12:00", end: "00:00" },
  ];
  assert.throws(() => addPeriod(whole), { code: "noRoom" });
});

/* A program of states : get_schedule puts a `state` on each slot beside the
 * temperature its level asks for, and the card carries both along. */
const STATES = [
  { time: "06:00", state: "presence", temperature: 19 },
  { time: "22:00", state: "night", temperature: 17 },
];

test("a slot added to a program of states takes the state in charge there", () => {
  assert.deepEqual(addSlot(STATES)[1], {
    time: "14:00",
    state: "presence",
    temperature: 19,
  });
});

test("before the first slot it takes the slot carried from the day before", () => {
  const late = [{ time: "20:00", state: "night", temperature: 17 }];
  const carried = { time: "22:00", state: "absence", temperature: 16 };
  assert.deepEqual(addSlot(late, carried)[0], {
    time: "10:00",
    state: "absence",
    temperature: 16,
  });
});

test("the limit is the one the program answered", () => {
  assert.throws(() => addSlot(STATES, null, 2), { code: "full" });
});

test("a state is changed with the temperature it stands for", () => {
  const next = writeSlot(STATES, 0, { state: "absence", temperature: 16 });
  assert.deepEqual(next[0], { time: "06:00", state: "absence", temperature: 16 });
});

test("text from outside the card cannot become markup", () => {
  assert.equal(
    escapeHtml(`<img src=x onerror="a('b')">&`),
    "&lt;img src=x onerror=&quot;a(&#39;b&#39;)&quot;&gt;&amp;"
  );
  assert.equal(escapeHtml(19.5), "19.5");
});

// --- a tank's time ranges (245-251) ---------------------------------------

const TANK = { step: 15, minimum: 480 };

test("a tank's day adds up to the minimum it declares", () => {
  const day = [
    { start: "00:00", end: "06:00" },
    { start: "22:00", end: "00:00" },
  ];
  checkRanges(day, TANK);
  assert.throws(() => checkRanges([day[0]], TANK), { code: "dayMinimum", value: 8 });
});

test("a tank's day is never left without a range", () => {
  assert.throws(() => checkRanges([], { step: 15 }), { code: "dayMinimum" });
});

test("a tank's ranges fall on its step", () => {
  assert.throws(() => checkRanges([{ start: "00:10", end: "12:00" }], TANK), {
    code: "step",
    value: 15,
  });
});
