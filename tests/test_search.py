from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_search_outcome(self):
        self.before(3)
        result = run(self.path, 'search', {'request_id': 'u', 'channel': '纤维', 'query': '棉纱', 'depth': 1})
        for column, expected in {'served': ['10/b'], 'baseline': ['10/a']}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'probes', 'u'))

    def test_probes_filter(self):
        self.before(4)
        items = query(self.path, 'probes', criteria={'request_id': 'u'})
        self.assertEqual(1, items['total'])
        self.assertEqual('u', items['items'][0]['request_id'])

    def test_search_idempotent_retry(self):
        self.before(3)
        body = {'request_id': 'u', 'channel': '纤维', 'query': '棉纱', 'depth': 1}
        result = run(self.path, 'search', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'search', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_search_stale_write(self):
        self.before(4)
        self.denied('search', {'request_id': 'u', 'channel': '纤维', 'query': '棉纱', 'depth': 1}, 'outdated', expected=0)

    def test_probes_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'probes', 'u')
        versions = query(self.path, 'probes', 'u', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_request_id(self):
        self.before(3)
        body = {'request_id': 'u', 'channel': '纤维', 'query': '棉纱', 'depth': 1}
        del body['request_id']
        self.denied('search', body, 'missing')

    def test_invalid_request_after_4(self):
        self.before(4)
        self.denied('search', {'request_id': 'u', 'channel': '纤维', 'query': '湿度', 'depth': 2}, 'invalid_request')
