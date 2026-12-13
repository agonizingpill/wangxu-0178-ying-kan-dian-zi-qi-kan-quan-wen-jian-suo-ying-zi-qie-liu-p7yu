"""劣化自动回退。业务写入与关联状态变更共享一个事务。"""
import statistics
from domain.switches import SwitchesRecord as Model
from runtime.validation import require, shape, check

TABLE = 'switches'
COMMAND = 'inspect'
TITLE = '劣化自动回退'
INPUTS = {
    'inspection': 'str',
    'channel': 'str',
}
OUTPUTS = ['pairs', 'delta', 'reverted']


def apply(_u, body):
    shape(body, INPUTS)
    inspection = check('inspection', body['inspection'], str)
    channel = check('channel', body['channel'], str)
    one = _u.one
    rows = _u.rows
    save = _u.save
    old = _u.one(TABLE, inspection)
    r = one('routes', channel)
    require(r and r['engine'] == 'headline', 'no_challenger')
    require(not old, 'sealed_window')
    current = sum((a['rev'] for a in rows('articles') if a['channel'] == channel))
    sample = []
    for j in rows('judgments'):
        q = one('probes', j['request_id'])
        if q['channel'] == channel and q['generation'] == r['rev'] and (q['corpus'] == current):
            sample.append(j['lift'])
    pairs = len(sample)
    delta = statistics.fmean(sample) if sample else 0.0
    reverted = pairs >= r['minimum'] and delta <= -r['margin']
    if reverted:
        r['engine'] = 'term'
        save('routes', r)
    return _u.save(TABLE, {
        'inspection': inspection,
        'channel': channel,
        'pairs': pairs,
        'delta': delta,
        'reverted': reverted,
    })
