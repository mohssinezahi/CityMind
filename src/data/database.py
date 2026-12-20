"""SQLite transactionnel ; import complet atomique, notes mises à jour par clé."""
import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.data.validation import validate_dataset, validate_frame


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript('''
                CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS places (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS ratings (
                    user_id TEXT REFERENCES users(id), place_id TEXT REFERENCES places(id),
                    payload TEXT NOT NULL, PRIMARY KEY(user_id, place_id));
                CREATE TABLE IF NOT EXISTS groups (name TEXT PRIMARY KEY, members TEXT NOT NULL);
            ''')

    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.execute('PRAGMA foreign_keys=ON')
        return conn

    def initialized(self):
        with self.connect() as conn:
            return bool(conn.execute('SELECT COUNT(*) FROM users').fetchone()[0])

    def replace(self, users, places, ratings):
        frames = validate_dataset(users, places, ratings)
        with self.connect() as conn:
            for table in ['ratings', 'users', 'places']:
                conn.execute(f'DELETE FROM {table}')
            for table, frame in zip(['users', 'places', 'ratings'], frames):
                for row in json.loads(frame.to_json(orient='records')):
                    payload = json.dumps(row, ensure_ascii=False)
                    if table == 'ratings':
                        conn.execute('INSERT INTO ratings VALUES (?,?,?)', (row['user_id'], row['place_id'], payload))
                    else:
                        key = 'user_id' if table == 'users' else 'place_id'
                        conn.execute(f'INSERT INTO {table} VALUES (?,?)', (row[key], payload))
            valid_ids = set(frames[0].user_id)
            for name, members in conn.execute('SELECT name,members FROM groups').fetchall():
                remaining = [u for u in json.loads(members) if u in valid_ids]
                conn.execute('UPDATE groups SET members=? WHERE name=?', (json.dumps(remaining), name))

    def load(self):
        from src.data.validation import REQUIRED
        with self.connect() as conn:
            return tuple(pd.DataFrame([json.loads(r[0]) for r in conn.execute(f'SELECT payload FROM {t}')],
                columns=None if conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] else REQUIRED[t])
                for t in ['users', 'places', 'ratings'])

    def save_group(self, name, members, new_users=None):
        if not name.strip() or not members or len(set(members)) != len(members):
            raise ValueError('Nom et participants distincts requis.')
        additions = [] if not new_users else json.loads(
            validate_frame(pd.DataFrame(new_users),'users').to_json(orient='records'))
        with self.connect() as conn:
            known = {r[0] for r in conn.execute('SELECT id FROM users')}
            added_ids = {r['user_id'] for r in additions}
            if added_ids & known or not added_ids <= set(members):
                raise ValueError('Les nouveaux profils doivent être distincts et appartenir au groupe.')
            if not set(members) <= known | added_ids:
                raise ValueError('Participant inconnu.')
            for row in additions:
                conn.execute('INSERT INTO users VALUES (?,?)', (row['user_id'],json.dumps(row,ensure_ascii=False)))
            conn.execute('INSERT OR REPLACE INTO groups VALUES (?,?)', (name.strip(), json.dumps(members)))

    def groups(self):
        with self.connect() as conn:
            return {n: json.loads(m) for n, m in conn.execute('SELECT name,members FROM groups')}
