from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_judge_outcome(self):
        self.before(4)
        result = run(self.path, 'judge', {'request_id': 'u', 'target': '10/a'})
        for column, expected in {'lift': -1.0}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'judgments', 'u'))

    def test_judgments_filter(self):
        self.before(5)
        items = query(self.path, 'judgments', criteria={'request_id': 'u'})
        self.assertEqual(1, items['total'])
        self.assertEqual('u', items['items'][0]['request_id'])

    def test_judge_idempotent_retry(self):
        self.before(4)
        body = {'request_id': 'u', 'target': '10/a'}
        result = run(self.path, 'judge', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'judge', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_judge_stale_write(self):
        self.before(5)
        self.denied('judge', {'request_id': 'u', 'target': '10/a'}, 'outdated', expected=0)

    def test_judgments_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'judgments', 'u')
        versions = query(self.path, 'judgments', 'u', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_request_id(self):
        self.before(4)
        body = {'request_id': 'u', 'target': '10/a'}
        del body['request_id']
        self.denied('judge', body, 'missing')

    def test_wrong_article_after_4(self):
        self.before(4)
        self.denied('judge', {'request_id': 'u', 'target': '10/z'}, 'wrong_article')

    def test_duplicate_vote_after_5(self):
        self.before(5)
        self.denied('judge', {'request_id': 'u', 'target': '10/b'}, 'duplicate_vote')
