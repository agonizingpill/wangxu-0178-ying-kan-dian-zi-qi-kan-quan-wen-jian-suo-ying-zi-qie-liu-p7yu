from tests import StoreCase
from runtime.commands import run, query


class BusinessCases(StoreCase):
    def test_index_text_outcome(self):
        self.before(0)
        result = run(self.path, 'index_text', {'doi': '10/a', 'channel': '纤维', 'title': '纤维检测', 'full_text': '棉纱拉伸 棉纱强度 棉纱湿度', 'withdrawn': False})
        for column, expected in {'doi': '10/a'}.items():
            self.assertEqual(expected, result[column])
        self.assertEqual(result, query(self.path, 'articles', '10/a'))

    def test_articles_filter(self):
        self.before(1)
        items = query(self.path, 'articles', criteria={'doi': '10/a'})
        self.assertEqual(1, items['total'])
        self.assertEqual('10/a', items['items'][0]['doi'])

    def test_index_text_idempotent_retry(self):
        self.before(0)
        body = {'doi': '10/a', 'channel': '纤维', 'title': '纤维检测', 'full_text': '棉纱拉伸 棉纱强度 棉纱湿度', 'withdrawn': False}
        result = run(self.path, 'index_text', body, token='retry')
        snapshot = self.state()
        self.assertEqual(result, run(self.path, 'index_text', body, token='retry'))
        self.assertEqual(snapshot, self.state())

    def test_index_text_stale_write(self):
        self.before(1)
        self.denied('index_text', {'doi': '10/a', 'channel': '纤维', 'title': '纤维检测', 'full_text': '棉纱拉伸 棉纱强度 棉纱湿度', 'withdrawn': False}, 'outdated', expected=0)

    def test_articles_history(self):
        self.before(len(self.flow))
        latest = query(self.path, 'articles', '10/a')
        versions = query(self.path, 'articles', '10/a', history=True)
        self.assertEqual(latest, versions[-1]['snapshot'])
        self.assertEqual(list(range(1, latest['rev']+1)), [v['rev'] for v in versions])

    def test_missing_doi(self):
        self.before(0)
        body = {'doi': '10/a', 'channel': '纤维', 'title': '纤维检测', 'full_text': '棉纱拉伸 棉纱强度 棉纱湿度', 'withdrawn': False}
        del body['doi']
        self.denied('index_text', body, 'missing')

    def test_move_channel_after_1(self):
        self.before(1)
        self.denied('index_text', {'doi': '10/a', 'channel': '经济', 'title': '纤维检测', 'full_text': '棉纱拉伸 棉纱强度 棉纱湿度', 'withdrawn': False}, 'move_channel')
