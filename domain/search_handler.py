"""同请求双路检索。业务写入与关联状态变更共享一个事务。"""
import math
from domain.probes import ProbesRecord as Model
from runtime.validation import require, shape, check

TABLE = 'probes'
COMMAND = 'search'
TITLE = '同请求双路检索'
INPUTS = {
    'request_id': 'str',
    'channel': 'str',
    'query': 'str',
    'depth': 'int',
}
OUTPUTS = ['baseline', 'enhanced', 'served', 'corpus', 'generation']


def apply(_u, body):
    shape(body, INPUTS)
    request_id = check('request_id', body['request_id'], str)
    channel = check('channel', body['channel'], str)
    query = check('query', body['query'], str)
    depth = check('depth', body['depth'], int)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, request_id)
    r = one('routes', channel)
    require(r and (not old), 'invalid_request')
    require(any((a['channel'] == channel and (not a['withdrawn']) for a in rows('articles'))), 'empty_channel')
    terms = set(query.casefold().split())
    require(terms and 1 <= depth <= 50, 'bad_query')
    a_scores, b_scores = ({}, {})
    generation, corpus = (r['rev'], 0)
    for a in rows('articles'):
        if a['channel'] != channel:
            continue
        corpus += a['rev']
        if a['withdrawn']:
            continue
        hits = sum((a['full_text'].casefold().count(t) for t in terms))
        title_hits = sum((t in a['title'].casefold() for t in terms))
        if hits + title_hits:
            a_scores[a['doi']] = hits + title_hits
            b_scores[a['doi']] = math.log1p(hits) + title_hits * r['boost']
    baseline = sorted(a_scores, key=lambda x: (-a_scores[x], x))[:depth]
    enhanced = sorted(b_scores, key=lambda x: (-b_scores[x], x))[:depth]
    served = enhanced if r['engine'] == 'headline' else baseline
    return _u.save(TABLE, {
        'request_id': request_id,
        'channel': channel,
        'query': query,
        'depth': depth,
        'baseline': baseline,
        'enhanced': enhanced,
        'served': served,
        'corpus': corpus,
        'generation': generation,
    })
