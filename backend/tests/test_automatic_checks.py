import csv
import io
from app.automatic_checks import automatic_checks
from test_first_slice import make_client

ID = '12ff0fc6-42ea-4b33-aa1f-8bd5fe95b9c0'
EVIDENCE = [{'id': ID, 'text': 'Five books.'}]

def test_word_overlap_is_not_correctness_and_citations_checked():
    case = {'expected_answer': 'Five minutes but not beyond the workshop start time.', 'answerable': True}
    checks = automatic_checks(case, 'completed', f'Five minutes. [{ID}]', EVIDENCE)['checks']
    assert checks[0]['status'] == 'signal'
    assert 'does not establish correctness' in checks[0]['detail']
    assert checks[1]['status'] == 'signal'
    assert 'does not establish' in checks[1]['detail']
    unknown = automatic_checks(case, 'completed', 'Five minutes [00000000-0000-0000-0000-000000000000]', EVIDENCE)
    assert unknown['checks'][1]['status'] == 'attention'

def test_abstention_signals_do_not_claim_automatic_pass():
    case = {'expected_answer': 'The document does not say.', 'answerable': False}
    auto = automatic_checks(case, 'completed', 'I do not know. It is definitely yes.', EVIDENCE, {'abstention':'pass'})
    assert auto['checks'][2]['status'] == 'signal'
    assert 'unsupported claims' in auto['checks'][2]['detail']
    assert auto['review_comparison']['manual'] == 'pass'
    assert 'not an abstention grade' in auto['review_comparison']['detail']
    assert automatic_checks(case, 'completed', 'Unclear.', EVIDENCE)['checks'][2]['status'] == 'attention'
    assert automatic_checks(case, 'failed', None, EVIDENCE)['checks'][0]['status'] == 'not_available'

class Provider:
    def generate(self, messages):
        return 'I do not know.', 1, 2

def test_checks_available_on_saved_comparison_and_csv_without_overwriting_reviews():
    with make_client(Provider()) as client:
        doc = client.post('/documents', json={'filename':'library.md','content':'# Library\nBooks may be borrowed.'}).json()
        case = {'id':'dvd','question':'Are DVDs available?','expected_answer':'The document does not say.','answerable':False}
        dataset = client.post('/datasets', json={'name':'Library','document_id':doc['id'],'cases':[case]}).json()
        comparison = client.post('/comparisons', json={'dataset_id':dataset['id'],'prompt_a':'a','prompt_b':'b'}).json()
        result = comparison['results'][0]
        client.put(f"/comparison-results/{result['id']}/review", json={'abstention':'pass'})
        reopened = client.get(f"/comparisons/{comparison['id']}").json()
        assert reopened['results'][0]['review']['abstention'] == 'pass'
        assert reopened['results'][0]['automatic_checks']['review_comparison']['manual'] == 'pass'
        export = client.get(f"/comparisons/{comparison['id']}/export")
        rows = list(csv.DictReader(io.StringIO(export.text)))
        assert rows[0]['checks_version'] == 'signals-v1'
        assert rows[0]['uncertainty_signal'] == 'signal'
        assert rows[0]['abstention'] == 'pass'
