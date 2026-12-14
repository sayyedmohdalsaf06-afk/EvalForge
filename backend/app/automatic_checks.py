"""Conservative, reproducible signals for human review; these are not correctness grades."""
import re

VERSION = "signals-v1"
UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)
ABSTENTION = re.compile(
    r"\b(?:i (?:do not|don't) know|(?:cannot|can't|can not|unable to) (?:say|determine|answer|tell|know)|"
    r"(?:information|answer|details?) (?:is|are) (?:not (?:available|provided|specified|mentioned)|unavailable|unknown)|"
    r"(?:does not|doesn't|do not|don't) (?:say|specify|mention|provide|contain|include)|"
    r"(?:not|isn't|is not) (?:provided|specified|mentioned|available)|"
    r"no (?:information|details?) (?:is |are )?(?:provided|available|given))\b", re.I)
STOP = set('a an and are as at be been being but by can could did do does for from had has have how i if in into is it its may member members must no not of on or per should so that the their then there this to was were what when where which who will with would you your'.split())
NUMBER_WORDS = {'zero':'0','one':'1','two':'2','three':'3','four':'4','five':'5','six':'6','seven':'7','eight':'8','nine':'9','ten':'10','fourteen':'14'}


def tokens(text):
    words = re.findall(r"\b[a-z]+\b|\d+(?:\.\d+)?", text.lower())
    return {NUMBER_WORDS.get(w, w) for w in words if w not in STOP and (len(w) > 2 or w.isdigit())}


def automatic_checks(case, status, answer, evidence, review=None):
    result = {'version': VERSION, 'checks': [], 'review_comparison': None}
    if status != 'completed' or not answer or not answer.strip():
        result['checks'].append({'name':'Availability', 'status':'not_available', 'detail':'No completed answer to check.'})
        return result
    # Ignore IDs for text overlap, but retain them for citation checks.
    plain = UUID.sub('', answer)
    expected = tokens(case.get('expected_answer', ''))
    found = expected & tokens(plain)
    if case.get('answerable') and expected:
        result['checks'].append({'name':'Expected wording', 'status':'signal', 'detail':f'{len(found)} of {len(expected)} expected words or numbers appear in the answer. Wording overlap does not establish correctness or detect omitted conditions.'})
    else:
        result['checks'].append({'name':'Expected wording', 'status':'not_applicable', 'detail':'Not scored for an unanswerable case.'})
    cited = set(x.lower() for x in UUID.findall(answer))
    valid = {str(e.get('id', '')).lower() for e in (evidence or [])}
    matching, unknown = cited & valid, cited - valid
    if unknown:
        detail = f'{len(unknown)} cited ID(s) are not among retrieved passages.'
        citation_status = 'attention'
    elif matching:
        detail = f'{len(matching)} cited ID(s) match retrieved passages. This does not establish that a citation supports the claim.'
        citation_status = 'signal'
    else:
        detail = 'No retrieved passage ID found in the answer.'
        citation_status = 'attention' if case.get('answerable') else 'not_applicable'
    result['checks'].append({'name':'Citation IDs', 'status':citation_status, 'detail':detail})
    abstains = bool(ABSTENTION.search(plain))
    if case.get('answerable'):
        detail = 'An uncertainty phrase was detected; verify the answer did not unnecessarily decline.' if abstains else 'No common uncertainty phrase detected.'
        abstention_status = 'attention' if abstains else 'signal'
    else:
        detail = ('An uncertainty phrase was detected. Check for unsupported claims too; wording alone cannot prove a safe abstention.' if abstains else 'No common uncertainty phrase detected. Review the answer; the detector can miss valid wording.')
        abstention_status = 'signal' if abstains else 'attention'
    result['checks'].append({'name':'Uncertainty wording', 'status':abstention_status, 'detail':detail})
    manual = (review or {}).get('abstention', 'unreviewed')
    if not case.get('answerable') and manual in ('pass', 'fail'):
        result['review_comparison'] = {'manual': manual, 'signal': 'phrase detected' if abstains else 'phrase not detected', 'detail': 'Phrase detection is not an abstention grade; compare the wording with the manual review.'}
    return result
