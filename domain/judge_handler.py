"""编辑命中反馈。业务写入与关联状态变更共享一个事务。"""

from domain.judgments import JudgmentsRecord as Model
from runtime.validation import require, shape, check

TABLE = 'judgments'
COMMAND = 'judge'
TITLE = '编辑命中反馈'
INPUTS = {
    'request_id': 'str',
    'target': 'str',
}
OUTPUTS = ['lift']


def apply(_u, body):
    shape(body, INPUTS)
    request_id = check('request_id', body['request_id'], str)
    target = check('target', body['target'], str)
    one = _u.one
    rows = _u.rows
    old = _u.one(TABLE, request_id)
    q = one('probes', request_id)
    a = one('articles', target)
    require(q and a and (a['channel'] == q['channel']) and (not a['withdrawn']), 'wrong_article')
    require(not old, 'duplicate_vote')
    require(sum((x['rev'] for x in rows('articles') if x['channel'] == q['channel'])) == q['corpus'], 'corpus_changed')
    require(q['generation'] == one('routes', q['channel'])['rev'], 'route_changed')
    b, h = (q['baseline'], q['enhanced'])
    lift = (1.0 / (h.index(target) + 1) if target in h else 0.0) - (1.0 / (b.index(target) + 1) if target in b else 0.0)
    return _u.save(TABLE, {
        'request_id': request_id,
        'target': target,
        'lift': lift,
    })
