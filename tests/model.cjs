const assert = require("node:assert/strict");
const fs = require("node:fs");
const model = require("../site/model.js");
global.window = {};
require("../site/basic.js");
const { RULES, BASIC, INTERNAL } = window;
const gz = (name) =>
  require("node:zlib")
    .gunzipSync(fs.readFileSync("results/" + name + ".tsv.gz"))
    .toString("utf8")
    .trim()
    .split("\n")
    .filter(Boolean)
    .map((row) => row.split("\t"));
const payments = gz("instalments");
const expected = gz("balances").slice(1);
assert.equal(payments.length, expected.length);
for (const [i, [id, ...docs]] of payments.entries()) {
  const lines = docs.map((t) => t.split(":").map(Number));
  assert.deepEqual([id, ...model.instalments(lines).map(String)], expected[i]);
}
assert.equal(model.instalments([]), null);
assert.equal(
  model.instalments([
    [0, 1, 1, 1, 2],
    [2015, 3, Number.MAX_SAFE_INTEGER, 3, 1],
    [2016, 5, 1, 5, 1],
  ]),
  null,
);
console.log("Paired payments checked in JavaScript:", payments.length);
assert.equal(BASIC.length, 151);
assert.equal(new Set(RULES.map((r) => r[0])).size, 145);
assert.deepEqual(INTERNAL[97], [98, 99]);
assert.deepEqual(INTERNAL[55], [47, 49]);
assert.equal(model.fold(" Administração PÚBLICA "), "administracaopublica");
assert.equal(
  model.parallel(
    [
      [4, "1"],
      [6, "2-A"],
    ],
    [
      [2, "1"],
      [10, "2-A"],
    ],
  ),
  true,
);
assert.equal(
  model.parallel(
    [
      [4, "1"],
      [6, "1"],
    ],
    [
      [2, "1"],
      [10, "1"],
    ],
  ),
  false,
);
assert.equal(
  model.parallel(
    [
      [4, "1"],
      [6, "2"],
    ],
    [
      [4, "2"],
      [6, "1"],
    ],
  ),
  false,
);
assert.equal(model.parallel([], []), false);
for (let n = 1325; n <= 1374; ++n) {
  const matches = ["1327..1329", "1330..1336", "1338..1372"].filter((label) =>
    model.covers(label, String(n)),
  );
  assert.equal(matches.length, +(n >= 1327 && n <= 1372 && n !== 1337));
}
assert.equal(model.covers("1327..1329", "1328-A"), false);
assert.equal(model.covers("652-A", "652-A"), true);
assert.equal(model.covers("652-A", "652"), false);
assert.deepEqual(model.votes(32, 16, 16), [true, false, false]);
assert.deepEqual(model.person(40, 19, true, false, false), [true, true, false]);
assert.equal(
  model.wage(202607, 5760, 160, 5760, 160, 2560, 80).result,
  "three",
);
assert.equal(model.wage(202607, 2960, 80, 2960, 80, 5120, 160).result, "below");
assert.equal(
  model.wage(202602, 5760, 160, 5760, 160, 2560, 80).result,
  "review",
);
let assertions = 0;
for (const [n, mode, terms, cn, pt] of RULES) {
  assert(n >= 1 && n <= 145 && mode && cn && pt);
  const values = terms.map((t) => t[2]);
  assert(model.applies(terms, values));
  for (const i of values.keys()) {
    for (const v of [!values[i], null]) {
      const next = values.slice();
      next[i] = v;
      assert(!model.applies(terms, next));
      assertions++;
    }
  }
}
console.log("Rule checks with changed or unknown premises:", assertions);
if (process.argv.includes("--compare")) {
  const lines = fs.readFileSync(0, "utf8").trim().split("\n");
  const cast = (x) => (x === "true" ? true : x === "false" ? false : Number(x));
  let rule = 0,
    votes = 0,
    people = 0,
    schedules = 0,
    wages = 0;
  for (const line of lines) {
    const [name, ...input] = line.split(" ");
    const v = input.map(cast);
    if (name === "rule") {
      const [n, mode, terms] = RULES[rule++];
      assert.deepEqual(v, [n, terms.length, true]);
    } else if (name === "votes") {
      assert.deepEqual(model.votes(...v.slice(0, 3)), v.slice(3), line);
      votes++;
    } else if (name === "person") {
      assert.deepEqual(model.person(...v.slice(0, 5)), v.slice(5), line);
      people++;
    } else if (name === "schedule") {
      assert.deepEqual(model.schedule(v[0]) || [0, 0, 0, 0], v.slice(1), line);
      schedules++;
    } else if (name === "wage") {
      const { result, equal } = model.wage(...v.slice(0, 7));
      assert.equal(result, input[7], line);
      assert.equal(equal, v[8], line);
      wages++;
    } else assert.fail(line);
  }
  assert.equal(rule, RULES.length);
  assert.equal(
    votes,
    [0, 1, 2, 3, 7, 31, 32, 33, 34].reduce(
      (v, t) => v + ((t + 2) * (t + 5)) / 2,
      0,
    ),
  );
  assert.equal(people, 272);
  assert.equal(schedules, 14);
  assert.equal(wages, 504);
  console.log("Lean / JavaScript identical:", {
    rule,
    votes,
    people,
    schedules,
    wages,
  });
}
