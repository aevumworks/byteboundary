// Default Unicode lowercase for chunks already split at Unicode scalar boundaries.
// Greek Final_Sigma is the context-dependent default lowercasing rule.
// Locale-sensitive casing and malformed UTF-16 are deliberately out of scope.
const cased = /\p{Cased}/u;
const ignorable = /\p{Case_Ignorable}/u;

export class LowercaseStream {
  #previousCased = false;
  #pending = null;
  #closed = false;
  #limit;
  #highWater = 0;

  constructor({maxPending = 65536} = {}) {
    if (!Number.isSafeInteger(maxPending) || maxPending < 0 || maxPending > 1000000)
      throw new RangeError("maxPending must be an integer from 0 to 1000000");
    this.#limit = maxPending;
  }

  get pendingHighWater() { return this.#highWater; }

  #flush(nextCased, output) {
    if (this.#pending === null) return;
    output.push(nextCased ? "\u03c3" : "\u03c2", this.#pending.join(""));
    this.#pending = null;
  }

  write(chunk) {
    if (this.#closed) throw new Error("stream is closed");
    if (typeof chunk !== "string" || !chunk.isWellFormed() || chunk.length > 1000000) {
      this.#closed = true;
      throw new TypeError("require a well-formed scalar-boundary chunk of at most 1000000 UTF-16 units");
    }
    const output = [];
    for (const ch of chunk) {
      // Case_Ignorable takes precedence even when a character is also Cased.
      const ignore = ignorable.test(ch);
      if (this.#pending !== null) {
        if (ignore) {
          if (this.#pending.length >= this.#limit) {
            this.#closed = true;
            this.#pending = null;
            throw new RangeError("pending sigma context exceeds the configured bound");
          }
          this.#pending.push(ch.toLowerCase());
          this.#highWater = Math.max(this.#highWater, this.#pending.length);
          continue;
        }
        this.#flush(cased.test(ch), output);
      }
      if (ch === "\u03a3" && this.#previousCased) {
        this.#pending = [];
      } else {
        output.push(ch.toLowerCase());
      }
      if (!ignore) this.#previousCased = cased.test(ch);
    }
    return output.join("");
  }

  finish() {
    if (this.#closed) throw new Error("stream is closed");
    this.#closed = true;
    const output = [];
    this.#flush(false, output);
    return output.join("");
  }
}
