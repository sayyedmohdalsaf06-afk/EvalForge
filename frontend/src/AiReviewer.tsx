import {useState} from 'react';
import {post} from './api';
import type {Result, Suggestion} from './api';

export function AiReviewer({result, busy, onSuggestion}: {result: Result; busy:boolean; onSuggestion:(value:Suggestion)=>void}) {
  const suggestion = result.ai_review;
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  async function run() {
    setLoading(true);
    setError('');
    try {
      onSuggestion(await post<Suggestion>(`/comparison-results/${result.id}/ai-review`, {}));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to get a suggestion.');
    } finally {
      setLoading(false);
    }
  }
  return <section className="auto-checks">
    <b>AI reviewer</b>
    {suggestion ? <>
      <p>{suggestion.model} · {suggestion.version}</p>
      {(['correctness', 'faithfulness', 'abstention'] as const).map(key => {
        const finding = suggestion.findings[key];
        if (!finding) return null;
        const manual = result.review?.[key];
        return <div className="auto-row" key={key}>
          <b>{key} · {finding.grade}</b><p>{finding.reason}</p>
          {manual && manual !== 'unreviewed' && <small>Your saved grade: {manual}</small>}
        </div>;
      })}
    </> : <>
      <p>Send this question, answer, expected answer and evidence to Groq for one suggested review.</p>
      <button className="secondary" disabled={loading || busy} onClick={run}>
        {loading ? 'Reviewing…' : 'Suggest grades'}
      </button>
    </>}
    {error && <p role="alert">{error}</p>}
  </section>;
}
