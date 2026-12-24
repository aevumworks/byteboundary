import {createInterface} from 'node:readline';
import {PassThrough} from 'node:stream';
import {once} from 'node:events';
import {setTimeout} from 'node:timers/promises';
import {pathToFileURL} from 'node:url';

// Fixed synthetic line-framing experiment, separate from decoder audits.
async function collect(parts, options) {
  const input = new PassThrough();
  const reader = createInterface({input, terminal: false, ...options});
  const lines = [];
  reader.on('line', line => lines.push(line));
  const done = once(reader, 'close');
  for (let i = 0; i < parts.length; i++) {
    if (i) await setTimeout(250);
    input.write(Buffer.from(parts[i], 'utf8'));
  }
  input.end();
  await done;
  return lines;
}

export async function replay() {
  const split = ['甲\r', '\n乙\r\n'];
  const infinite = {crlfDelay: Infinity};
  const fixtures = [
    ['uncut_default', [split.join('')], {}, ['甲','乙']],
    ['delayed_default', split, {}, ['甲','','乙']],
    ['delayed_infinity', split, infinite, ['甲','乙']],
    ['intentional_blank_infinity', ['甲\r','\n\r\n乙\r\n'], infinite, ['甲','','乙']],
    ['bare_cr_infinity', ['甲\r','乙\r'], infinite, ['甲','乙']],
  ];
  const cases = await Promise.all(fixtures.map(async ([name, parts, opts, expected]) => {
    const lines = await collect(parts, opts);
    return {name, bytes_hex: Buffer.from(parts.join('')).toString('hex'), lines, expected};
  }));
  return {node: process.version, nominal_delay_ms: 250, cases};
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const report = await replay();
  console.log(JSON.stringify(report, null, 2));
  if (report.cases.some(c => JSON.stringify(c.lines) !== JSON.stringify(c.expected))) process.exitCode = 1;
}
