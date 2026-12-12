// Counterparts of the executable predicates exported by Lean.
const Model = {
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
  fold(s) {
    return s
      .normalize("NFD")
      .replace(/[\u0300-\u036f\s]/g, "")
      .toLowerCase();
  },
};
if (typeof module !== "undefined") module.exports = Model;
