import {test} from 'node:test';
import assert from 'node:assert/strict';
import {attentionSummary, caseNeedsAttention, needsAttention} from '../src/attention.ts';
import type {Comparison, Result} from '../src/api.ts';

const result = (case_id:string, variant:string, status='completed', signal='signal') => ({case_id, variant, status, automatic_checks:{checks:[{status:signal}]}} as Result);

test('flags failed, missing and review signals without treating ordinary signals as failures', () => {
  assert.equal(needsAttention(result('a','A')), false);
  assert.equal(needsAttention(result('a','A','failed')), true);
  assert.equal(needsAttention(result('a','A','completed','attention')), true);
  assert.equal(needsAttention(undefined), true);
});

test('counts individual flagged answers and sorts flagged cases without losing their paired answers', () => {
  const comparison = {cases:[{id:'good'},{id:'flagged'},{id:'missing'}],results:[result('good','A'),result('good','B'),result('flagged','A','failed'),result('flagged','B'),result('missing','A')]} as Comparison;
  const summary = attentionSummary(comparison);
  assert.equal(summary.answers, 2);
  assert.deepEqual(summary.cases.map(c=>c.id), ['flagged','missing','good']);
  assert.equal(caseNeedsAttention(comparison,'good'), false);
  assert.equal(caseNeedsAttention(comparison,'missing'), true);
  assert.equal(comparison.results.length, 5);
});

test('zero attention is not inferred from unreviewed human ratings', () => {
  const comparison = {cases:[{id:'c'}],results:[result('c','A'),result('c','B')]} as Comparison;
  assert.equal(attentionSummary(comparison).answers, 0);
});
