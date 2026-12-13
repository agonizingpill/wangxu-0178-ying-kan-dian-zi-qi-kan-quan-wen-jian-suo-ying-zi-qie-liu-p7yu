"""栏目语料。业务写入与关联状态变更共享一个事务。"""

from domain.articles import ArticlesRecord as Model
from runtime.validation import require, shape, check

TABLE = 'articles'
COMMAND = 'index_text'
TITLE = '栏目语料'
INPUTS = {
    'doi': 'str',
    'channel': 'str',
    'title': 'str',
    'full_text': 'str',
    'withdrawn': 'bool',
}
OUTPUTS = []


def apply(_u, body):
    shape(body, INPUTS)
    doi = check('doi', body['doi'], str)
    channel = check('channel', body['channel'], str)
    title = check('title', body['title'], str)
    full_text = check('full_text', body['full_text'], str)
    withdrawn = check('withdrawn', body['withdrawn'], bool)

    old = _u.one(TABLE, doi)
    require('/' in doi and len(doi) <= 120, 'invalid_doi')
    require(not old or old['channel'] == channel, 'move_channel')
    if old and old['withdrawn']:
        require(withdrawn, 'cannot_restore')
    require(len(full_text) >= 8, 'short_text')
    return _u.save(TABLE, {
        'doi': doi,
        'channel': channel,
        'title': title,
        'full_text': full_text,
        'withdrawn': withdrawn,
    })
