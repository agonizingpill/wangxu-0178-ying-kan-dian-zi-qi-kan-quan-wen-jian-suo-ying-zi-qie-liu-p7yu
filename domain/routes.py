"""检索路由的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class RoutesRecord:
    channel: str
    minimum: int
    margin: float
    boost: int
    engine: str
    rev: int

    identity = 'channel'
    schema = """
CREATE TABLE IF NOT EXISTS "routes" (
    "channel" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("channel")) > 0),
    "minimum" INTEGER NOT NULL,
    "margin" REAL NOT NULL,
    "boost" INTEGER NOT NULL,
    "engine" TEXT NOT NULL CHECK(length(trim("engine")) > 0),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);

"""

    def __post_init__(self):
        self.channel = check('channel', self.channel, str)
        self.minimum = check('minimum', self.minimum, int)
        self.margin = check('margin', self.margin, float)
        self.boost = check('boost', self.boost, int)
        self.engine = check('engine', self.engine, str)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.channel, 'different_record')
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
            self.channel,
            self.minimum,
            self.margin,
            self.boost,
            self.engine,
            self.rev,
        )
        db.execute('''
            INSERT INTO "routes" ("channel", "minimum", "margin", "boost", "engine", "rev")
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT("channel") DO UPDATE SET
                "minimum" = excluded."minimum",
                "margin" = excluded."margin",
                "boost" = excluded."boost",
                "engine" = excluded."engine",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            channel=row['channel'],
            minimum=row['minimum'],
            margin=row['margin'],
            boost=row['boost'],
            engine=row['engine'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "routes" WHERE "channel" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "routes" ORDER BY "channel"')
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
        source = ' FROM "routes" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "channel" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
