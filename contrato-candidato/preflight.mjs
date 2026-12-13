import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {Readable} from 'node:stream';
export async function verifyBytes(stream, expected) {
  if (typeof expected !== 'string' || !/^[a-f0-9]{64}$/.test(expected)) throw Error('missing trusted digest');
  const hash = createHash('sha256');
  for await (const chunk of stream) hash.update(chunk);
  if (hash.digest('hex') !== expected) throw Error('digest mismatch');
  return true;
}
export const verifyFile = (path, expected) => verifyBytes(createReadStream(path), expected);
if (process.argv.includes('--self-test')) {
  const bytes = 'synthetic fixture';
  const digest = createHash('sha256').update(bytes).digest('hex');
  test('matching bytes', async () => assert.equal(await verifyBytes(Readable.from([bytes]), digest), true));
  test('changed bytes', async () => assert.rejects(verifyBytes(Readable.from(['changed']), digest)));
  test('missing digest', async () => assert.rejects(verifyBytes(Readable.from([bytes]), null)));
}
