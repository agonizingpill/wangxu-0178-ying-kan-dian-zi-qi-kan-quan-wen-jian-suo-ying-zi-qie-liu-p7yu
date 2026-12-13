from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_inspect_outcome(self):
        self.before(6)
        result = run(self.path, 'inspect', {'inspection': 'r', 'channel': '纤维'})
        for column, expected in {'reverted': False}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'switches', 'r'))

    def test_switches_filter(self):
        self.before(7)
        items = query(self.path, 'switches', criteria={'inspection': 'r'})
        self.assertEqual(1, items['total'])
        self.assertEqual('r', items['items'][0]['inspection'])

    def test_inspect_idempotent_retry(self):
        self.before(6)
        body = {'inspection': 'r', 'channel': '纤维'}
        result = run(self.path, 'inspect', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'inspect', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_inspect_stale_write(self):
        self.before(7)
        self.denied('inspect', {'inspection': 'r', 'channel': '纤维'}, 'outdated', expected=0)

    def test_switches_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'switches', 'r')
        versions = query(self.path, 'switches', 'r', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_inspection(self):
        self.before(6)
        body = {'inspection': 'r', 'channel': '纤维'}
        del body['inspection']
        self.denied('inspect', body, 'missing')

    def test_sealed_window_after_7(self):
        self.before(7)
        self.denied('inspect', {'inspection': 'r', 'channel': '纤维'}, 'sealed_window')

    def test_no_challenger_after_10(self):
        self.before(10)
        self.denied('inspect', {'inspection': 'w', 'channel': '纤维'}, 'no_challenger')
