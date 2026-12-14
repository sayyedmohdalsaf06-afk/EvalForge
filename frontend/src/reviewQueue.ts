import type {Result} from './api';

export function pendingReviews(results: Result[]) {
  return results.filter(result =>
    result.status === 'completed' && result.answer?.trim() && !result.ai_review
  );
}
