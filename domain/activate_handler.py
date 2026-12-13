"""检索路由。业务写入与关联状态变更共享一个事务。"""

from domain.routes import RoutesRecord as Model
from runtime.validation import require, shape, check

TABLE = 'routes'
COMMAND = 'activate'
TITLE = '检索路由'
INPUTS = {
    'channel': 'str',
    'minimum': 'int',
    'margin': 'float',
    'boost': 'int',
}
OUTPUTS = ['engine']


def apply(_u, body):
    shape(body, INPUTS)
    channel = check('channel', body['channel'], str)
    minimum = check('minimum', body['minimum'], int)
    margin = check('margin', body['margin'], float)
    boost = check('boost', body['boost'], int)
    rows = _u.rows
    old = _u.one(TABLE, channel)
    require(2 <= minimum <= 500 and 0 < margin <= 1, 'unsafe_guard')
    require(1 <= boost <= 20, 'bad_boost')
    require(any((not a['withdrawn'] and a['channel'] == channel for a in rows('articles'))), 'empty_channel')
    require(not old or old['engine'] == 'term', 'active_trial')
    engine = 'headline'
    return _u.save(TABLE, {
        'channel': channel,
        'minimum': minimum,
        'margin': margin,
        'boost': boost,
        'engine': engine,
    })
