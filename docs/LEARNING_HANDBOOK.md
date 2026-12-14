# Learning EvalForge through one question

Start with “How many books can a member borrow?” Imagine a library policy that says “Members may borrow up to five books at a time.” By following that one sentence through the app, you can explain the project from import to export.

## 1. How does the sentence reach the model?

Importing Markdown splits the text into passages of up to 800 characters. Neighboring passages overlap by 100 characters so a sentence near a boundary has a better chance of surviving intact. Each passage gets an ID, text offsets and a section label. EvalForge records the document content hash so you can identify which text a run used.

The encoder represents each passage as a list of 384 numbers called an embedding. When someone asks a question, the same encoder turns the question into a vector. Cosine similarity measures how closely two vectors point in the same direction. EvalForge selects the highest-ranking passages from this document. A high score indicates similarity. Read the text to decide whether it actually answers the question.

**Trace it in code.** Start at `split_markdown` and `cosine`, then follow the import and question endpoints. [Retrieval](../backend/app/retrieval.py) · [API entry points](../backend/app/main.py)

## 2. What exactly are we comparing?

A test case stores a question, its expected answer, its answerability, and its split. For each selected case, EvalForge retrieves passages once. Prompt A and Prompt B each get the same question and passages. The expected answer is held back during generation. The reviewer gets it later to judge the generated answer.

Both responses belong to one **pair**. Five cases give ten generation calls. If only A returns an answer for a case, you can inspect A individually. Count that case separately when reporting an A/B comparison, because the pair is incomplete.

Development cases guide prompt changes. Held-out cases are questions reserved until those changes are finished. Repeatedly changing the prompt to fix a held-out question turns it into a development example. [Comparison workflow](../backend/app/evaluations.py)

## 3. How do I read an answer?

| Question to ask | Library example | What to record |
| --- | --- | --- |
| Did it answer the question correctly? | “Ten books” disagrees with the expected five. | Correctness fails. |
| Does the supplied passage support the claim? | The actual rule explicitly allows up to five. | Faithfulness fails for “ten books.” |
| Is the information missing? | The policy says nothing about DVDs. “The document does not say” acknowledges the gap. | Abstention passes for this unanswerable case. |

Correctness and faithfulness can come apart. Suppose retrieval supplies only the opening hours and the model happens to answer “five books.” The number matches the expected answer, but the supplied passage gives the reviewer no support for that claim. Inspecting the retrieved text tells you where to investigate.

## 4. Which review should I trust?

**Automatic signals** inspect text locally. They count overlapping words, recognize citation IDs and detect uncertainty phrases. Even “ten books at a time” shares words with the expected answer. A valid citation ID tells you which passage to open. The passage itself tells you whether it supports the claim.

**AI review** sends the question, reference answer, retrieved passages and candidate answer to Groq. Answerable cases receive correctness and faithfulness suggestions. Unanswerable cases receive an abstention suggestion. Each grade comes with a reason and can be inconclusive. The saved suggestion records the reviewer version and model.

**Your review** is your own assessment. When you disagree with a suggestion, read the evidence, select the appropriate grade, explain the disagreement in Notes and save it. Bulk review saves AI grades without filling in the human review form. [Automatic checks](../backend/app/automatic_checks.py) · [AI reviewer](../backend/app/ai_reviewer.py)

## 5. What did the finished exercise show?

In the five-question library run, both prompts answered four questions covered by the document and one about DVDs. The exported AI grades showed eight responses passing correctness and faithfulness and two passing abstention. A separate run deliberately instructed Prompt B to say “ten books.” The AI reviewer identified the contradiction with the five-book rule.

These observations support two specific claims: the review-to-export workflow worked for those cases, and the reviewer caught that planted error. The sample was small, and the same provider served generation and review. The exercise did not measure how often the reviewer misses errors across other policies or domains.

## Three-minute demo using a saved run

| Time | Show | Explain |
| --- | --- | --- |
| 0:00–0:40 | Open the saved comparison for the deliberately wrong answer. | “I tested two prompts with the same library question and the same retrieved policy.” |
| 0:40–1:30 | Show Prompt A's five books and Prompt B's ten. Expand the evidence. | “The policy gives us a direct way to decide which answer is supported.” |
| 1:30–2:20 | Open the existing AI grades for B. Point to the reason and then to the separate human review fields. | “A citation check can flag a missing ID. The reviewer also explains the factual contradiction.” |
| 2:20–3:00 | Show the previous five-case CSV and its AI grade columns. | “Each row identifies a case and prompt variant. This is a development example with a small set of questions.” |

## Rebuild the idea on paper

Write down a rule, a question, a reference answer and two candidate answers. With “Loans last 14 days,” try “Two weeks” and “Four weeks.” Grade each for correctness and support. Now remove the loan rule from the evidence. Which grade changes? The reference still supports the first answer's correctness, but the reviewer has lost the passage needed to establish faithfulness. This is the reason EvalForge saves the original evidence.
