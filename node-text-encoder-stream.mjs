import {pathToFileURL} from 'node:url';
import {Buffer} from 'node:buffer';

export function partitions(text) {
  if (typeof text !== 'string' || text.length > 64) throw new RangeError('Expected at most 64 UTF-16 code units');
  const result = [[text]];
  for (let i = 1; i < text.length; i++) {
    result.push([text.slice(0, i), text.slice(i)]);
    for (let j = i + 1; j < text.length; j++) {
      result.push([text.slice(0, i), text.slice(i, j), text.slice(j)]);
    }
  }
  return result;
}

// Read while writing: awaiting every write before consuming can stall on backpressure.
export async function streamEncode(parts) {
  const encoder = new TextEncoderStream();
  const collecting = (async () => {
    const output = [];
    for await (const chunk of encoder.readable) output.push(Buffer.from(chunk));
    return Buffer.concat(output);
  })();
  const writer = encoder.writable.getWriter();
  for (const part of parts) await writer.write(part);
  await writer.close();
  return collecting;
}

export async function audit(text) {
  const reference = Buffer.from(text, 'utf8');
  const encoder = new TextEncoder();
  const result = {utf16_units: text.length, partitions: 0, fresh_mismatch: 0,
    stream_mismatch: 0, predicted_mismatch: 0, predictor_disagreement: 0};
  for (const parts of partitions(text)) {
    const fresh = Buffer.concat(parts.map(p => Buffer.from(encoder.encode(p))));
    const streamed = await streamEncode(parts);
    let cut = 0;
    const predicted = parts.slice(0, -1).some(part => {
      cut += part.length;
      const before = text.charCodeAt(cut - 1), after = text.charCodeAt(cut);
      return before >= 0xd800 && before <= 0xdbff && after >= 0xdc00 && after <= 0xdfff;
    });
    const mismatch = !fresh.equals(reference);
    result.partitions++;
    result.fresh_mismatch += Number(mismatch);
    result.stream_mismatch += Number(!streamed.equals(reference));
    result.predicted_mismatch += Number(predicted);
    result.predictor_disagreement += Number(predicted !== mismatch);
  }
  return result;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const cases = {ascii: 'ABC', multilingual: 'A鹈🦤B', two_astral: '🦤🐦',
    literal_replacement: 'X�🦤', leading_bom: '\uFEFF🦤Z',
    isolated_surrogates: '\uD800A\uDC00🦤', terminal_high: 'Z\uD800'};
  const results = {};
  for (const [name, text] of Object.entries(cases)) results[name] = await audit(text);
  console.log(JSON.stringify({node: process.version, results}, null, 2));
}
