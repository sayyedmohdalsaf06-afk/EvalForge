import type {Comparison, Result, TestCase} from './api';

export function needsAttention(result: Result | undefined): boolean {
  if (!result || result.status !== 'completed') return true;
  if (Object.values(result.ai_review?.findings ?? {}).some(finding => finding.grade === "fail" || finding.grade === "inconclusive")) return true;
  return result.automatic_checks.checks.some(check => check.status === 'attention');
}

export function attentionSummary(comparison: Comparison): {answers: number; cases: TestCase[]} {
  let answers = 0;
  const ranked = comparison.cases.map((testCase, index) => {
    const flagged = ['A', 'B'].filter(variant => needsAttention(comparison.results.find(result => result.case_id === testCase.id && result.variant === variant))).length;
    answers += flagged;
    return {testCase, index, flagged};
  });
  ranked.sort((a, b) => Number(b.flagged > 0) - Number(a.flagged > 0) || a.index - b.index);
  return {answers, cases: ranked.map(item => item.testCase)};
}

export function caseNeedsAttention(comparison: Comparison, caseId: string): boolean {
  return ['A', 'B'].some(variant => needsAttention(comparison.results.find(result => result.case_id === caseId && result.variant === variant)));
}
