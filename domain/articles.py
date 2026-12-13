"""栏目语料的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class ArticlesRecord:
    doi: str
    channel: str
    title: str
    full_text: str
    withdrawn: bool
    rev: int

    identity = 'doi'
    schema = """
CREATE TABLE IF NOT EXISTS "articles" (
    "doi" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("doi")) > 0),
    "channel" TEXT NOT NULL CHECK(length(trim("channel")) > 0),
    "title" TEXT NOT NULL CHECK(length(trim("title")) > 0),
    "full_text" TEXT NOT NULL CHECK(length(trim("full_text")) > 0),
    "withdrawn" INTEGER NOT NULL CHECK("withdrawn" IN (0, 1)),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "articles_channel" ON "articles"("channel", "doi");
CREATE INDEX IF NOT EXISTS "articles_title" ON "articles"("title", "doi");
CREATE INDEX IF NOT EXISTS "articles_full_text" ON "articles"("full_text", "doi");
"""

    def __post_init__(self):
        self.doi = check('doi', self.doi, str)
        self.channel = check('channel', self.channel, str)
        self.title = check('title', self.title, str)
        self.full_text = check('full_text', self.full_text, str)
        self.withdrawn = check('withdrawn', self.withdrawn, bool)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.doi, 'different_record')
            require(previous['rev'] + 1 == self.rev, 'revision_gap')
        else:
            require(self.rev == 1, 'no_predecessor')
        before = previous or {}
        changes = {}
        for field, value in self.as_record().items():
            if field in ('rev', self.identity):
                continue
            if field not in before or before[field] != value:
                changes[field] = {'from': before.get(field), 'to': value}
        return changes

    def write(self, db):
        parameters = (
            self.doi,
            self.channel,
            self.title,
            self.full_text,
            self.withdrawn,
            self.rev,
        )
        db.execute('''
            INSERT INTO "articles" ("doi", "channel", "title", "full_text", "withdrawn", "rev")
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT("doi") DO UPDATE SET
                "channel" = excluded."channel",
                "title" = excluded."title",
                "full_text" = excluded."full_text",
                "withdrawn" = excluded."withdrawn",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            doi=row['doi'],
            channel=row['channel'],
            title=row['title'],
            full_text=row['full_text'],
            withdrawn=bool(row['withdrawn']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "articles" WHERE "doi" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "articles" ORDER BY "doi"')
        return [cls.unpack(item) for item in cursor]

    @classmethod
    def select(cls, db, criteria, limit, offset):
        kinds = {column.name: column.type for column in fields(cls)}
        clauses = []
        parameters = []
        require(type(criteria) is dict, 'invalid_filter')
        for name, raw in criteria.items():
            require(name in kinds, 'unknown_filter', name)
            kind = kinds[name]
            value = check(name, raw, kind)
            if kind in (dict, list):
                value = encode(value)
            clauses.append(f'"{name}" = ?')
            parameters.append(value)
        condition = ' AND '.join(clauses) or '1'
        source = ' FROM "articles" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "doi" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
