// Nonoverlapping literal replacement on JavaScript UTF-16 code units.
// This intentionally models replaceAll(search, () => replacement), not
// regex replacement, $ substitutions, or byte-to-text decoding.
export class LiteralReplaceStream {
  #search;
  #replacement;
  #carry = "";
  #closed = false;
  #highWater = 0;

  constructor(search, replacement) {
    if (typeof search !== "string" || !search.length || search.length > 4096 ||
        typeof replacement !== "string" || replacement.length > 4096)
      throw new TypeError("require a nonempty literal search and bounded replacement");
    this.#search = search;
    this.#replacement = replacement;
  }

  get pendingHighWater() { return this.#highWater; }

  write(chunk) {
    if (this.#closed) throw new Error("stream is closed");
    if (typeof chunk !== "string" || chunk.length > 65536) {
      this.#closed = true;
      throw new TypeError("require a string chunk of at most 65536 UTF-16 units");
    }
    const source = this.#carry + chunk;
    const pieces = [];
    let from = 0, produced = 0;
    for (;;) {
      const index = source.indexOf(this.#search, from);
      if (index < 0) break;
      produced += index - from + this.#replacement.length;
      if (produced > 8 * 1024 * 1024) {
        this.#closed = true;
        this.#carry = "";
        throw new RangeError("output expansion exceeds per-write budget");
      }
      pieces.push(source.slice(from, index), this.#replacement);
      from = index + this.#search.length;
    }
    const safe = Math.max(from, source.length - this.#search.length + 1);
    if (produced + safe - from > 8 * 1024 * 1024) {
      this.#closed = true;
      this.#carry = "";
      throw new RangeError("output expansion exceeds per-write budget");
    }
    pieces.push(source.slice(from, safe));
    this.#carry = source.slice(safe);
    this.#highWater = Math.max(this.#highWater, this.#carry.length);
    return pieces.join("");
  }

  finish() {
    if (this.#closed) throw new Error("stream is closed");
    this.#closed = true;
    const rest = this.#carry;
    this.#carry = "";
    return rest;
  }
}
