// Expenses per category. Amounts are whole cents; dates are ISO strings in UTC.
export class Tally {
  #entries = [];

  add(category, cents, whenUtc) {
    if (!Number.isInteger(cents) || cents <= 0) throw new RangeError("cents must be a positive integer");
    this.#entries.push({ category: category.trim().toLowerCase(), cents, whenUtc });
  }

  total(category) {
    const name = category.trim().toLowerCase();
    return this.#entries.filter((e) => e.category === name).reduce((sum, e) => sum + e.cents, 0);
  }

  categories() {
    return [...new Set(this.#entries.map((e) => e.category))].sort();
  }
}
