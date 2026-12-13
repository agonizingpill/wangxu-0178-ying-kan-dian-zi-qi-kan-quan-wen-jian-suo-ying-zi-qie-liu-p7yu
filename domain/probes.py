"""同请求双路检索的记录、数据约束与检索。"""
from dataclasses import dataclass, asdict, fields
from runtime.validation import check, require
from runtime.codec import decode, encode


@dataclass(slots=True)
class ProbesRecord:
    request_id: str
    channel: str
    query: str
    depth: int
    baseline: list
    enhanced: list
    served: list
    corpus: int
    generation: int
    rev: int

    identity = 'request_id'
    schema = """
CREATE TABLE IF NOT EXISTS "probes" (
    "request_id" TEXT NOT NULL PRIMARY KEY CHECK(length(trim("request_id")) > 0),
    "channel" TEXT NOT NULL CHECK(length(trim("channel")) > 0),
    "query" TEXT NOT NULL CHECK(length(trim("query")) > 0),
    "depth" INTEGER NOT NULL,
    "baseline" TEXT NOT NULL CHECK(json_valid("baseline") AND json_type("baseline") = 'array'),
    "enhanced" TEXT NOT NULL CHECK(json_valid("enhanced") AND json_type("enhanced") = 'array'),
    "served" TEXT NOT NULL CHECK(json_valid("served") AND json_type("served") = 'array'),
    "corpus" INTEGER NOT NULL,
    "generation" INTEGER NOT NULL,
    "rev" INTEGER NOT NULL CHECK(rev > 0)
);
CREATE INDEX IF NOT EXISTS "probes_channel" ON "probes"("channel", "request_id");
CREATE INDEX IF NOT EXISTS "probes_query" ON "probes"("query", "request_id");
"""

    def __post_init__(self):
        self.request_id = check('request_id', self.request_id, str)
        self.channel = check('channel', self.channel, str)
        self.query = check('query', self.query, str)
        self.depth = check('depth', self.depth, int)
        self.baseline = check('baseline', self.baseline, list)
        self.enhanced = check('enhanced', self.enhanced, list)
        self.served = check('served', self.served, list)
        self.corpus = check('corpus', self.corpus, int)
        self.generation = check('generation', self.generation, int)
        self.rev = check('rev', self.rev, int)
        require(self.rev > 0, 'invalid_revision')

    def as_record(self):
        return asdict(self)

    def difference(self, previous):
        if previous is not None:
            require(previous[self.identity] == self.request_id, 'different_record')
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
            self.request_id,
            self.channel,
            self.query,
            self.depth,
            encode(self.baseline),
            encode(self.enhanced),
            encode(self.served),
            self.corpus,
            self.generation,
            self.rev,
        )
        db.execute('''
            INSERT INTO "probes" ("request_id", "channel", "query", "depth", "baseline", "enhanced", "served", "corpus", "generation", "rev")
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT("request_id") DO UPDATE SET
                "channel" = excluded."channel",
                "query" = excluded."query",
                "depth" = excluded."depth",
                "baseline" = excluded."baseline",
                "enhanced" = excluded."enhanced",
                "served" = excluded."served",
                "corpus" = excluded."corpus",
                "generation" = excluded."generation",
                "rev" = excluded."rev"
        ''', parameters)

    @classmethod
    def unpack(cls, row):
        return cls(
            request_id=row['request_id'],
            channel=row['channel'],
            query=row['query'],
            depth=row['depth'],
            baseline=decode(row['baseline']),
            enhanced=decode(row['enhanced']),
            served=decode(row['served']),
            corpus=row['corpus'],
            generation=row['generation'],
            rev=row['rev'],
        ).as_record()

    @classmethod
    def find(cls, db, ref):
        row = db.execute(
            'SELECT * FROM "probes" WHERE "request_id" = ?', (ref,)
        ).fetchone()
        if row is None:
            return None
        return cls.unpack(row)

    @classmethod
    def scan(cls, db):
        cursor = db.execute('SELECT * FROM "probes" ORDER BY "request_id"')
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
        source = ' FROM "probes" WHERE ' + condition
        count = db.execute('SELECT COUNT(*)' + source, parameters).fetchone()[0]
        cursor = db.execute(
            'SELECT *' + source + ' ORDER BY "request_id" LIMIT ? OFFSET ?',
            parameters + [limit, offset],
        )
        items = [cls.unpack(row) for row in cursor]
        end = offset + len(items)
        return {'total': count, 'items': items, 'next': end if end < count else None}
