// Counterparts of the executable predicates exported by Lean.
const Model = {
  validDay(s) {
    if (typeof s !== "string" || !/^(?!0000)\d{4}-\d{2}-\d{2}$/.test(s))
      return false;
    const d = new Date(s + "T00:00:00Z");
    return Number.isFinite(d.valueOf()) && d.toISOString().slice(0, 10) === s;
  },
  period(label) {
    const m =
      /^(?:生效|部份生效|部分生效) （生效期間：(\d{4}-\d{2}-\d{2}) - (\d{4}-\d{2}-\d{2})）$/.exec(
        label || "",
      );
    return m && Model.validDay(m[1]) && Model.validDay(m[2]) && m[1] <= m[2]
      ? [m[1], m[2]]
      : null;
  },
  position(bounds, day) {
    // ISO dates are sorted lexicographically. Both printed days are included.
    if (!bounds || !Model.validDay(day)) return null;
    return day < bounds[0] ? "before" : day > bounds[1] ? "after" : "inside";
  },
  instalments(rows) {
    if (!rows || rows.length < 3 || rows[0][0] !== 0) return null;
    if (
      !rows.every(
        (r) =>
          r.length === 5 && r.every((n) => Number.isSafeInteger(n) && n >= 0),
      )
    )
      return null;
    const [[, , a, , b], ...lines] = rows;
    let left = 0,
      right = 0,
      changed = 0;
    for (const [year, , cn, , pt] of lines) {
      if (year < 1900 || year > 2099) return null;
      left += cn;
      right += pt;
      if (cn !== pt) changed++;
    }
    return [left, right].every(Number.isSafeInteger)
      ? [lines.length, a, b, left, right, changed]
      : null;
  },
  schedule(ym) {
    const month = ym % 100;
    if (month < 1 || month > 12 || ym < 202011 || ym > 202612) return null;
    if (ym < 202401) return [6656, 1536, 256, 32];
    if (ym < 202601) return [7072, 1632, 272, 34];
    return [7280, 1680, 280, 35];
  },
  wage(ym, a, h, b, j, c, k) {
    const prior = (d) => d - (d % 100 === 1 ? 89 : 1);
    const r = Model.schedule(ym)?.[3];
    const hours = h + j + k,
      pay = a + b + c;
    const defined = !!r && h > 0 && j > 0 && k > 0;
    const equal =
      defined && a * j * k + b * h * k + c * h * j >= 3 * r * h * j * k;
    let result = "review";
    if (r && k > 0 && c >= r * k) result = "month";
    else if (
      defined &&
      Model.schedule(prior(ym))?.[3] === r &&
      Model.schedule(prior(prior(ym)))?.[3] === r
    ) {
      result = pay >= r * hours ? "three" : "below";
    }
    return { result, equal, pay, hours, rate: r };
  },
  votes(total, present, yes) {
    const quorum = total > 0 && present <= total && total <= 2 * present;
    const valid = quorum && yes <= present;
    return [quorum, valid && 2 * yes > total, valid && 3 * yes >= 2 * total];
  },
  person(age, years, chinese, born, domicile) {
    // Chinese or Portuguese citizens, no status derived from parents.
    const permanent = (chinese || domicile) && (born || years >= 7);
    return [
      permanent,
      chinese && permanent && years >= 15,
      chinese && permanent && age >= 40 && years >= 20,
    ];
  },
  applies(terms, values) {
    return terms.every((term, i) => term[2] === values[i]);
  },
  covers(label, query) {
    const interval = /^(\d+)\.\.(\d+)$/.exec(label);
    if (!interval) return query === label;
    return (
      /^\d+$/.test(query) && +interval[1] <= +query && +query <= +interval[2]
    );
  },
  parallel(left, right) {
    // Each item is [text position, printed article number]. Repeated numbers
    // can come from separate annexes or instruments on the same page.
    return (
      left.length > 0 &&
      left.length === right.length &&
      new Set(left.map(([, id]) => id)).size === left.length &&
      left.every(([, id], i) => id === right[i][1])
    );
  },
  fold(s) {
    return s
      .normalize("NFD")
      .replace(/[\u0300-\u036f\s]/g, "")
      .toLowerCase();
  },
};
if (typeof module !== "undefined") module.exports = Model;
