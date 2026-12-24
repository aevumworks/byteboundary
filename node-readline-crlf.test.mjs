import test from 'node:test';
import assert from 'node:assert/strict';
import {replay} from './node-readline-crlf.mjs';

test('readline timing affects CRLF framing; Infinity preserves explicit blank lines', async () => {
  const {cases} = await replay();
  for (const c of cases) assert.deepEqual(c.lines, c.expected, c.name);
  assert.equal(cases[0].bytes_hex, cases[1].bytes_hex);
  assert.equal(cases[0].bytes_hex, cases[2].bytes_hex);
});
