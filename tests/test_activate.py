from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_activate_outcome(self):
        self.before(2)
        result = run(self.path, 'activate', {'channel': '纤维', 'minimum': 2, 'margin': 0.3, 'boost': 4})
        for column, expected in {'engine': 'headline'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'routes', '纤维'))

    def test_routes_filter(self):
        self.before(3)
        items = query(self.path, 'routes', criteria={'channel': '纤维'})
        self.assertEqual(1, items['total'])
        self.assertEqual('纤维', items['items'][0]['channel'])

    def test_activate_idempotent_retry(self):
        self.before(2)
        body = {'channel': '纤维', 'minimum': 2, 'margin': 0.3, 'boost': 4}
        result = run(self.path, 'activate', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'activate', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_activate_stale_write(self):
        self.before(3)
        self.denied('activate', {'channel': '纤维', 'minimum': 2, 'margin': 0.3, 'boost': 4}, 'outdated', expected=0)

    def test_routes_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'routes', '纤维')
        versions = query(self.path, 'routes', '纤维', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_channel(self):
        self.before(2)
        body = {'channel': '纤维', 'minimum': 2, 'margin': 0.3, 'boost': 4}
        del body['channel']
        self.denied('activate', body, 'missing')

    def test_active_trial_after_3(self):
        self.before(3)
        self.denied('activate', {'channel': '纤维', 'minimum': 2, 'margin': 0.4, 'boost': 3}, 'active_trial')

    def test_empty_channel_after_1(self):
        self.before(1)
        self.denied('activate', {'channel': '机械', 'minimum': 2, 'margin': 0.3, 'boost': 2}, 'empty_channel')
