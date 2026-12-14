# EvalForge interview practice

## How would you describe EvalForge in 30 seconds?

“I built a local app that compares two prompts for answering questions from a document. It saves what each prompt saw, shows the two answers side by side and lets me inspect failures. In a library example, I deliberately changed a prompt to answer ten books. The reviewer showed that the policy allowed five and explained both failing grades.”

## Why save the exact passages and model messages?

A wrong answer can start with a missing passage or with a model misreading a good passage. I can reopen the comparison and examine what the model actually saw. Rerunning retrieval later could give me different evidence if the document or settings change.

## What makes the A/B comparison fair?

Each question is embedded and retrieved once for the pair. Both variants use the same ordered evidence, model and generation settings. The system prompt changes. The app alternates which variant runs first across questions. This controls some sources of variation, but one small run still leaves uncertainty about model variability and latency.

## Why include a question the document cannot answer?

Real users ask questions outside the document. If my test set rewarded only direct answers, a system that always guessed could look better than it is. The DVD question checks whether the assistant acknowledges that the library policy leaves DVD lending unspecified.

## How do you know the AI reviewer is reliable?

I have examples of it accepting a supported answer, recognizing appropriate abstention and catching a deliberately wrong number. To estimate reliability, I would freeze a held-out set with independent human labels, compare the AI and human grades per criterion, and count both missed errors and false alarms. Five development cases are too few for a general accuracy claim.

## Why keep word and citation checks if you have an AI reviewer?

The local checks are quick to inspect and use no provider quota. A missing citation can be found without asking another model. Semantic questions need the evidence: a wrong answer can contain the right keywords and cite a real passage. The interface exposes both the signal and the text behind it.

## How would you interpret the results if a model call failed?

I would report the failed call and the number of complete A/B pairs. For example, in five cases with one missing B answer, there are four complete pairs. I would use those four for paired quality comparisons and report the missing response separately. The failure still matters for availability.

## How did you reduce the cost of repeated review?

Each completed answer can have one saved AI suggestion. Batch review selects eligible answers without a suggestion and processes them sequentially. A later click can pick up the remaining work. Generation and review have separate costs: five questions and two prompts give ten generation calls, plus up to ten first-time AI reviews.

## How would you diagnose a 500 error in the UI?

I would first look at the frontend and backend logs. During the local walkthrough, Vite showed a refused connection to port 8000. That identified the backend as unreachable. Restarting Uvicorn and reopening the saved comparison recovered the run. A database or provider error would call for different evidence.

## What would change at larger scale?

The present ranker loads one document's passages and sorts them in Python. For large corpora I would measure retrieval time and relevance before moving ranking into an indexed vector query. A server-side job queue would also help long comparisons survive browser or server interruptions. Those are proposed improvements.

## How would you demonstrate the project without making performance claims?

Open a saved comparison, show the actual rule, show two different answers and explain the review decision. Then show the CSV row for that case and variant. Quote observed counts from that run and identify the dataset split. Report timing as observed on that setup; a speedup claim requires a controlled baseline and repeated measurements.
