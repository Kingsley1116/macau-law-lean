const assert = require("node:assert/strict");
const fs = require("node:fs");
const model = require("../site/model.js");
global.window = {};
require("../site/basic.js");
const { RULES, BASIC, INTERNAL } = window;
assert.equal(BASIC.length, 151);
assert.equal(new Set(RULES.map((r) => r[0])).size, 145);
assert.deepEqual(INTERNAL[97], [98, 99]);
assert.deepEqual(INTERNAL[55], [47, 49]);
assert.equal(model.fold(" Administração PÚBLICA "), "administracaopublica");
assert.deepEqual(model.votes(32, 16, 16), [true, false, false]);
assert.deepEqual(model.person(40, 19, true, false, false), [true, true, false]);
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
    people = 0;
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
  console.log("Lean / JavaScript identical:", { rule, votes, people });
}
