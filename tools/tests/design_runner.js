// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Runs the design logic of Circuit Studio (docs/circuit-studio/design.js) under Node and prints what it found as
// JSON. tools/tests/test_circuit_studio_editor.py reads that; nothing here needs a browser.
//
//   node tools/tests/design_runner.js <folder for exported projects>
"use strict";

const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..", "..");
const STUDIO = path.join(ROOT, "docs", "circuit-studio");
const D = require(path.join(STUDIO, "design.js"));
const board = JSON.parse(fs.readFileSync(path.join(STUDIO, "board.json"), "utf8"));
const parts = JSON.parse(fs.readFileSync(path.join(STUDIO, "parts.json"), "utf8")).parts;
const catalog = JSON.parse(fs.readFileSync(path.join(STUDIO, "studio-data.json"), "utf8"));
const library = new Map(parts.map((part) => [part.id, part]));
const outFolder = process.argv[2];
const official = (project) => JSON.parse(fs.readFileSync(path.join(ROOT, project.path, ".genius", "design.json"), "utf8"));
const rules = (verdict, level) => verdict[level].map((item) => item.rule);
const terminal = (component, name) => component.terminals.find((item) => item.name === name);

function fresh(name, ...ids) {
  const design = D.blank(name, board, new Date("2026-12-31T00:00:00Z"));
  return [design, ...ids.map((id) => D.addPart(design, library.get(id)))];
}
function wire(component, map) { for (const [name, pin] of Object.entries(map)) terminal(component, name).pin = pin; }
function write(name, built) {
  for (const file of built.files) { const target = path.join(outFolder, name, file.path); fs.mkdirSync(path.dirname(target), { recursive: true }); fs.writeFileSync(target, file.text); }
}

const result = { copies: [], rules: {}, files: {}, exports: {} };

// Every official project: a copy, its checks, its picture.
for (const project of catalog.projects) {
  const file = official(project);
  const entry = { id: project.id, editable: file.editable, wired: file.components.reduce((sum, component) => sum + component.terminals.filter((item) => Number.isInteger(item.pin)).length, 0) };
  try {
    const copy = D.fromOfficial(file, { release: "test" });
    const verdict = D.validate(copy, board, parts);
    const svg = D.render(copy, board, parts);
    Object.assign(entry, { blockers: verdict.blockers.map((item) => item.message), wires: (svg.match(/<g class="wire /g) || []).length, cards: (svg.match(/<g class="card /g) || []).length,
      hits: (svg.match(/class="hit"/g) || []).length, parent: copy.parent.id, stale: D.changedFromParent(copy), components: copy.components.length });
  } catch (error) { Object.assign(entry, { refused: error.kind, reason: error.message }); }
  result.copies.push(entry);
}

// The rules, one small design each.
{
  const [design, sonar] = fresh("Sonar", "hc-sr04");
  wire(sonar, { VCC: 11, GND: 12, TRIG: 36, ECHO: 2 });
  result.rules.five_volt_direct = rules(D.validate(design, board, parts), "blockers");
  terminal(sonar, "ECHO").level_shift = "divider";
  const good = D.validate(design, board, parts);
  result.rules.five_volt_divider = { blockers: rules(good, "blockers"), note: good.notes.map((item) => item.message).join(" ") };
  terminal(sonar, "ECHO").level_shift = "shifter";
  result.rules.five_volt_shifter = rules(D.validate(design, board, parts), "blockers");
  terminal(sonar, "ECHO").level_shift = "divider";
  result.files.sonar = D.serialise(design);
  result.exports.sonar = D.project(design, board, parts, { release: "test", date: new Date("2026-12-31T00:00:00Z") });
  write("zz_export_sonar", result.exports.sonar);
  result.rules.picture = D.render(design, board, parts);
  delete terminal(sonar, "ECHO").level_shift;
  wire(sonar, { VCC: 13 });
  terminal(sonar, "VCC").rail = "3V3";
  const low = D.validate(design, board, parts);
  result.rules.five_volt_part_on_3v3 = { blockers: rules(low, "blockers"), warnings: rules(low, "warnings") };
  wire(sonar, { VCC: 11, TRIG: 2 }); terminal(sonar, "VCC").rail = "5V";
  result.rules.output_on_input_only = rules(D.validate(design, board, parts), "blockers");
  const flash = board.pins.find((pin) => pin.flash);
  if (flash) { wire(sonar, { TRIG: flash.pin }); result.rules.flash_pin = rules(D.validate(design, board, parts), "blockers"); }
  wire(sonar, { TRIG: 36, GND: 11 });
  result.rules.ground_on_supply = rules(D.validate(design, board, parts), "blockers");
  wire(sonar, { GND: null });
  result.rules.no_ground = rules(D.validate(design, board, parts), "blockers");
  result.rules.options_for_output = D.pinOptions(design, board, sonar, terminal(sonar, "TRIG")).filter((option) => option.ok).map((option) => option.pin);
  result.rules.options_for_ground = D.pinOptions(design, board, sonar, terminal(sonar, "GND")).filter((option) => option.ok).map((option) => option.pin);
}
{
  const [design, one, two] = fresh("Two drivers", "hc-sr04", "hc-sr04");
  wire(one, { VCC: 11, GND: 12, TRIG: 36, ECHO: 2 }); wire(two, { VCC: 11, GND: 12, TRIG: 37, ECHO: 2 });
  for (const part of [one, two]) terminal(part, "ECHO").level_shift = "divider";
  result.rules.two_drivers = rules(D.validate(design, board, parts), "blockers");
  wire(two, { ECHO: 4, TRIG: 36 });
  const shared = D.validate(design, board, parts);
  result.rules.shared_output = { blockers: rules(shared, "blockers"), warnings: rules(shared, "warnings") };
}
{
  const [design, imu, screen, second] = fresh("I2C bus", "mpu6050", "oled-ssd1306-128x64", "mpu6050");
  for (const part of [imu, screen, second]) { const supply = part.terminals.find((item) => item.rail && item.rail !== "GND"); supply.pin = 13;
    part.terminals.find((item) => item.rail === "GND").pin = 12; wire(part, { SDA: 23, SCL: 18 }); }
  const bus = D.validate(design, board, parts);
  result.rules.shared_bus = { blockers: rules(bus, "blockers"), warnings: rules(bus, "warnings") };
  wire(second, { SDA: 18 });
  result.rules.bus_lines_mixed = rules(D.validate(design, board, parts), "blockers");
  design.components.pop();
  result.exports.bus = D.project(design, board, parts, { release: "test", date: new Date("2026-12-31T00:00:00Z") });
  write("zz_export_bus", result.exports.bus);
}
{
  const [design, servo] = fresh("Servo", "micro-servo");
  wire(servo, { Signal: 3, GND: 12 });
  const own = D.validate(design, board, parts);
  result.rules.own_supply = { blockers: rules(own, "blockers"), notes: rules(own, "notes") };
  terminal(servo, "VCC").pin = 11;
  result.rules.own_supply_wired = rules(D.validate(design, board, parts), "blockers");
  terminal(servo, "VCC").pin = null;
  const uart = board.pins.find((pin) => pin.uart0); wire(servo, { Signal: uart.pin });
  result.rules.uart0 = rules(D.validate(design, board, parts), "warnings");
  const boot = board.pins.find((pin) => pin.strapping && !pin.input_only && !pin.flash && !pin.uart0); wire(servo, { Signal: boot.pin });
  result.rules.boot = rules(D.validate(design, board, parts), "warnings");
}
{
  const [design, pot] = fresh("Analog", "potentiometer-10k");
  const signal = pot.terminals.find((item) => item.type === "adc");
  const adc2 = board.pins.find((pin) => pin.adc_unit === 2 && !pin.strapping && !pin.flash);
  const none = board.pins.find((pin) => pin.gpio !== null && !pin.adc_unit && !pin.flash && !pin.rail);
  signal.pin = adc2.pin; result.rules.adc2 = rules(D.validate(design, board, parts), "warnings");
  signal.pin = none.pin; result.rules.no_adc = rules(D.validate(design, board, parts), "blockers");
}

// The copy of Smart Home, as an exported project.
{
  const home = catalog.projects.find((project) => project.id === "application/smart_home_touch_control");
  const copy = D.fromOfficial(official(home), { release: "test" });
  result.exports.home = D.project(copy, board, parts, { release: "test", date: new Date("2026-12-31T00:00:00Z") });
  write("zz_export_home", result.exports.home);
  const relay = copy.components.find((component) => component.id === "relay_module");
  relay.terminals.find((item) => item.name.startsWith("IN2")).pin = 36;
  result.rules.copy_changed = { stale: D.changedFromParent(copy), parent: copy.parent.id };
}

// The file format.
{
  const good = JSON.parse(result.files.sonar);
  const attempt = (text) => { try { const parsed = D.parse(text); return { ok: true, design: parsed.design, notes: parsed.notes }; } catch (error) { return { ok: false, kind: error.kind, message: error.message }; } };
  result.files.round_trip = D.serialise(D.parse(result.files.sonar).design) === result.files.sonar;
  result.files.not_json = attempt("{ nope");
  result.files.other = attempt(JSON.stringify({ format: "other", schema: 1 }));
  result.files.newer = attempt(JSON.stringify({ ...good, schema: D.SCHEMA + 1 }));
  result.files.bad_pin = attempt(JSON.stringify({ ...good, components: [{ ...good.components[0], terminals: [{ name: "X", pin: 41 }] }] }));
  result.files.huge = attempt(JSON.stringify({ ...good, notes: "x".repeat(D.MAX_FILE_BYTES + 1) }));
  result.files.hostile = attempt(JSON.stringify({ ...good, name: "<script>alert(1)</script>", __proto__x: 1, token: "abc", extra: { deep: true },
    components: [{ ...good.components[0], onclick: "x", terminals: good.components[0].terminals.map((item) => ({ ...item, run: "x" })) }],
    sources: [{ path: "src/main.cpp", text: 'const char* WIFI_PASSWORD = "correct horse";\nconst int LED = 2;\n' }] }));
  result.files.bad_path = attempt(JSON.stringify({ ...good, sources: [{ path: "../../etc/passwd", text: "x" }] }));
  result.files.zip = Buffer.from(D.zip(result.exports.sonar.files, { folder: result.exports.sonar.folder, date: new Date(2026, 11, 31, 12, 0, 0) })).toString("base64");
  result.files.picture_of_hostile = D.render(D.sanitise({ ...good, name: '"><script>alert(1)</script>' }), board, parts);
}

for (const key of Object.keys(result.exports)) result.exports[key] = { folder: result.exports[key].folder, files: result.exports[key].files.map((file) => ({ path: file.path, text: file.text })), blockers: result.exports[key].verdict.blockers.length };
process.stdout.write(JSON.stringify(result));
