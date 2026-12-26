// A strict decoder for one already-separated ASCII form value, not a URL/query parser.
// '+' is a space; percent escapes represent UTF-8 bytes.
// A thrown error invalidates the entire stream, including previously emitted text.
export class FormComponentDecoder {
  #pending = '';
  #decoder = new TextDecoder('utf-8', {fatal: true, ignoreBOM: true});
  #closed = false;
  write(chunk) {
    if (this.#closed) throw new Error('decoder closed');
    try {
      if (typeof chunk !== 'string' || /[^A-Za-z0-9._~*+%\-]/.test(chunk))
        throw new TypeError('expected one ASCII form component');
      const input = this.#pending + chunk;
      this.#pending = '';
      const bytes = [];
      for (let i = 0; i < input.length; i++) {
        const ch = input[i];
        if (ch === '%') {
          const hex = input.slice(i+1, i+3);
          if (!/^[0-9a-fA-F]{0,2}$/.test(hex))
            throw new URIError('invalid percent escape');
          if (hex.length < 2) { this.#pending = '%' + hex; break; }
          bytes.push(parseInt(hex, 16)); i += 2;
        } else bytes.push(ch === '+' ? 32 : ch.charCodeAt(0));
      }
      return this.#decoder.decode(Uint8Array.from(bytes), {stream: true});
    } catch (error) { this.#closed = true; throw error; }
  }
  finish() {
    if (this.#closed) throw new Error('decoder closed');
    this.#closed = true;
    if (this.#pending) throw new URIError('truncated percent escape');
    return this.#decoder.decode();
  }
}
