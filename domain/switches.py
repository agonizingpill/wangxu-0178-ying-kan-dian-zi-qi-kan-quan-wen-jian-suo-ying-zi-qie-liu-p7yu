"""劣化自动回退的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class SwitchesRecord:
    inspection: str
    channel: str
    pairs: int
    delta: float
    reverted: bool
    rev: int

    identity = 'inspection'
    schema = """
CREATE TABLE IF NOT EXISTS "switches" (
    "inspection" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("inspection")) > 0),
    "channel" TEXT NOT NULL CHECK(length(trim("channel")) > 0),
    "pairs" INTEGER NOT NULL,
    "delta" REAL NOT NULL,
    "reverted" INTEGER NOT NULL CHECK("reverted" IN (0, 1)),
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "switches_channel" ON "switches"("channel", "inspection");
"""

    def __post_init__(self):
        self.inspection = check('inspection', self.inspection, str)
        self.channel = check('channel', self.channel, str)
        self.pairs = check('pairs', self.pairs, int)
        self.delta = check('delta', self.delta, float)
        self.reverted = check('reverted', self.reverted, bool)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.inspection, 'different_record')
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
            self.inspection,
            self.channel,
            self.pairs,
            self.delta,
            self.reverted,
            self.rev,
        )
        db.execute('''
            INSERT INTO "switches" ("inspection", "channel", "pairs", "delta", "reverted", "rev")
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT("inspection") DO UPDATE SET
                "channel" = excluded."channel",
                "pairs" = excluded."pairs",
                "delta" = excluded."delta",
                "reverted" = excluded."reverted",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            inspection=row['inspection'],
            channel=row['channel'],
            pairs=row['pairs'],
            delta=row['delta'],
            reverted=bool(row['reverted']),
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "switches" WHERE "inspection" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "switches" ORDER BY "inspection"')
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
        source = ' FROM "switches" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "inspection" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
