import test from 'node:test';
import assert from 'node:assert/strict';
import {pendingReviews} from '../src/reviewQueue.ts';
import {needsAttention} from '../src/attention.ts';

test('resuming a batch selects only completed answers without saved AI grades', () => {
  const ready = {id:'a', status:'completed', answer:'Five books.', automatic_checks:{checks:[]}};
  const saved = {...ready, id:'b', ai_review:{findings:{correctness:{grade:'inconclusive'}}}};
  const results = [ready, saved, {...ready,status:'failed'}, {...ready,answer:'  '}];
  assert.deepEqual(pendingReviews(results), [ready]);
  assert.equal(needsAttention(saved), true);
  assert.equal(needsAttention(ready), false);
});
