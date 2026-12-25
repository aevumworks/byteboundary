import assert from 'node:assert/strict';
import {test} from 'node:test';
import {audit, streamEncode} from './node-text-encoder-stream.mjs';

test('UTF-16 source cuts split a surrogate pair, not a UTF-8 input byte', async () => {
  const result = await audit('A鹈🦤B');
  assert.deepEqual(result, {utf16_units: 5, partitions: 11, fresh_mismatch: 4,
    stream_mismatch: 0, predicted_mismatch: 4, predictor_disagreement: 0});
});
test('all short combinations agree with UTF-16 cut predicate and whole encoding', async () => {
  const alphabet = ['A', '鹈', '🦤', '�', '\uD800', '\uDC00'];
  for (const a of ['', ...alphabet]) {
    for (const b of ['', ...alphabet]) {
      const r = await audit(a+b);
      assert.equal(r.stream_mismatch, 0);
      assert.equal(r.predictor_disagreement, 0);
    }
  }
});
test('pending upper surrogate, empty chunks and terminal replacement', async () => {
  for (const parts of [['\uD83E', '', '\uDDA4'], ['A\uD800', ''], ['', ''], ['\uD800','A','\uDC00']]) {
    assert.deepEqual(await streamEncode(parts), Buffer.from(parts.join('')));
  }
});

test('audit refuses input outside its finite replay budget', async () => {
  await assert.rejects(audit('A'.repeat(65)), RangeError);
});
