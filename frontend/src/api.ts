export type Review = {correctness: string; faithfulness: string; abstention: string; notes: string};
export type Evidence = {id: string; section: string; text: string; start_offset: number; end_offset: number; score: number};
export type AutomaticChecks = {version:string; checks:{name:string;status:string;detail:string}[]; review_comparison:{manual:string;signal:string;detail:string}|null};
export type Suggestion = {model:string; version:string; findings:Partial<Record<"correctness"|"faithfulness"|"abstention", {grade:string; reason:string}>>};
export type Result = {ai_review?:Suggestion|null; automatic_checks:AutomaticChecks; id:string; case_id:string; variant:string; status:string; answer:string|null; error:string|null; evidence:Evidence[]; messages:{role:string;content:string}[]; model_ms:number; input_tokens:number|null; output_tokens:number|null; review:Review|null};
export type TestCase = {id:string;question:string;expected_answer:string;answerable:boolean;expected_sources:string[];split:'development'|'held_out'};
export type Dataset = {id:string;name:string;document_id:string;cases:TestCase[]};
export type Comparison = {id:string;dataset_id:string;status:string;config:Record<string, unknown>;cases:TestCase[];summary:{cases:number;paired_successful_cases:number;failed_calls:number;unreviewed_successful_calls:number;missing_results:number};results:Result[]};
export type Attempt = {id:string;status:string;answer:string|null;error:string|null;evidence:Evidence[];messages:{role:string;content:string}[]};

export async function request<T>(path:string, options?:RequestInit):Promise<T> {
  const response = await fetch('/api' + path, { ...options, headers: {'Content-Type':'application/json', ...options?.headers} });
  if (!response.ok) {
    let detail = `Request failed (${response.status}).`;
    try { const body = await response.json(); if (typeof body.detail === 'string') detail = body.detail; } catch { /* Keep the HTTP status if the response is not JSON. */ }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}
export const post = <T,>(path:string, body:unknown) => request<T>(path,{method:'POST',body:JSON.stringify(body)});
export const put = <T,>(path:string, body:unknown) => request<T>(path,{method:'PUT',body:JSON.stringify(body)});
