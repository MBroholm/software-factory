"""Read-only validation of retained current runner state before startup."""
from contextlib import closing
import sqlite3
from .contracts import strict_json
from .ledger import Ledger,Conflict


def validate_database(path):
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as c:
        if c.execute('PRAGMA user_version').fetchone()[0]!=Ledger.SCHEMA_VERSION:
            raise Conflict('unsupported retained runner schema')
        Ledger.__new__(Ledger)._validate_schema(c,advanced=True)
        if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or c.execute('PRAGMA foreign_key_check').fetchone():
            raise Conflict('retained runner database integrity mismatch')
        for row in c.execute('SELECT payload FROM attempts'):
            if strict_json(row[0]).get('contract_version')!=2:
                raise Conflict('current-format Docker attempts required; legacy import is unsupported')
