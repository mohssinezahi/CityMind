"""Comptes et interactions réelles, isolés de la base de démonstration.

Toutes les opérations personnelles identifient l'acteur par une session opaque.
Les identifiants de profil envoyés par un formulaire ne donnent aucun droit.
"""
from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time
from uuid import uuid4

import pandas as pd

from src.data.fes import load_fes_places
from src.data.validation import REQUIRED, validate_frame


class AccessError(ValueError):
    pass


def _hash_password(password, salt):
    return hashlib.scrypt(password.encode('utf-8'),salt=bytes.fromhex(salt),
                          n=2**17,r=8,p=1,dklen=32,maxmem=256*1024*1024).hex()


def _digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def _now():
    return datetime.now(timezone.utc).isoformat()


class CommunityStore:
    def __init__(self,path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.executescript('''
                CREATE TABLE IF NOT EXISTS accounts (
                    id TEXT PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL, salt TEXT NOT NULL,
                    profile TEXT NOT NULL, stage INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES accounts(id), expires REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS login_attempts (identity TEXT NOT NULL, attempted REAL NOT NULL);
                CREATE INDEX IF NOT EXISTS attempt_lookup ON login_attempts(identity,attempted);
                CREATE TABLE IF NOT EXISTS feedback (
                    user_id TEXT REFERENCES accounts(id), place_id TEXT NOT NULL,
                    visit TEXT NOT NULL DEFAULT 'unknown' CHECK(visit IN ('unknown','visited','unvisited')),
                    rating INTEGER CHECK(rating BETWEEN 1 AND 5),
                    saved INTEGER NOT NULL DEFAULT 0, hidden INTEGER NOT NULL DEFAULT 0,
                    updated TEXT NOT NULL, PRIMARY KEY(user_id,place_id),
                    CHECK(rating IS NULL OR visit='visited'));
                CREATE TABLE IF NOT EXISTS friendships (
                    sender TEXT REFERENCES accounts(id), recipient TEXT REFERENCES accounts(id),
                    status TEXT NOT NULL CHECK(status IN ('pending','accepted','declined')),
                    created TEXT NOT NULL, PRIMARY KEY(sender,recipient), CHECK(sender<>recipient));
                CREATE TABLE IF NOT EXISTS social_groups (
                    id TEXT PRIMARY KEY, owner TEXT REFERENCES accounts(id), name TEXT NOT NULL, created TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS memberships (
                    group_id TEXT REFERENCES social_groups(id), user_id TEXT REFERENCES accounts(id),
                    status TEXT NOT NULL CHECK(status IN ('invited','accepted','declined')),
                    PRIMARY KEY(group_id,user_id));
                CREATE TABLE IF NOT EXISTS plans (
                    id TEXT PRIMARY KEY, group_id TEXT REFERENCES social_groups(id), author TEXT REFERENCES accounts(id),
                    title TEXT NOT NULL, scheduled TEXT NOT NULL, notes TEXT NOT NULL, items TEXT NOT NULL, created TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS attendance (
                    plan_id TEXT REFERENCES plans(id), user_id TEXT REFERENCES accounts(id),
                    answer TEXT CHECK(answer IN ('yes','maybe','no')), PRIMARY KEY(plan_id,user_id));
                CREATE TABLE IF NOT EXISTS suggestions (
                    id TEXT PRIMARY KEY, author TEXT REFERENCES accounts(id), payload TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending', created TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS extra_places (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            ''')

    def connect(self):
        c=sqlite3.connect(self.path,timeout=15)
        c.row_factory=sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        return c

    def register(self,username,password,display_name):
        username=username.strip().lower().lstrip('@')
        if not re.fullmatch(r'[a-z0-9_][a-z0-9_.]{2,29}',username):
            raise ValueError('Identifiant : 3 à 30 lettres sans accents, chiffres, points ou tirets bas.')
        if not 12 <= len(password) <= 128:
            raise ValueError('Choisissez un mot de passe de 12 à 128 caractères.')
        if not 1 <= len(display_name.strip()) <= 60:
            raise ValueError('Indiquez un prénom ou surnom de 1 à 60 caractères.')
        user_id='acct_'+uuid4().hex
        profile=dict(user_id=user_id,name=display_name.strip(),category_weights='{}',
                     preferred_tags='',disliked_categories='',demo_data=False)
        salt=secrets.token_hex(16)
        hashed=_hash_password(password,salt)
        try:
            with self.connect() as c:
                c.execute('INSERT INTO accounts VALUES (?,?,?,?,?,0,?)',
                          (user_id,username,hashed,salt,json.dumps(profile,ensure_ascii=False),_now()))
        except sqlite3.IntegrityError as exc:
            raise ValueError('Cet identifiant est déjà utilisé. Choisissez-en un autre.') from exc
        return self._new_session(user_id)

    def login(self,username,password):
        username=username.strip().lower().lstrip('@')
        identity=_digest(username)
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            c.execute('DELETE FROM login_attempts WHERE attempted<?',(time.time()-900,))
            if c.execute('SELECT COUNT(*) FROM login_attempts WHERE identity=?',(identity,)).fetchone()[0]>=5:
                raise AccessError('Trop de tentatives. Réessayez dans 15 minutes.')
            # Réserver la tentative avant la dérivation coûteuse, y compris en concurrence.
            c.execute('INSERT INTO login_attempts VALUES (?,?)',(identity,time.time()))
            row=c.execute('SELECT * FROM accounts WHERE username=?',(username,)).fetchone()
        valid_length=12 <= len(password) <= 128
        candidate=_hash_password(password if valid_length else 'invalid-password',row['salt'] if row else '00'*16)
        if not valid_length or not row or not hmac.compare_digest(candidate,row['password_hash']):
            raise AccessError('Identifiant ou mot de passe incorrect.')
        with self.connect() as c:
            c.execute('DELETE FROM login_attempts WHERE identity=?',(identity,))
        return self._new_session(row['id'])

    def _new_session(self,user_id):
        token=secrets.token_urlsafe(32)
        with self.connect() as c:
            c.execute('DELETE FROM sessions WHERE expires<=?',(time.time(),))
            c.execute('INSERT INTO sessions VALUES (?,?,?)',(_digest(token),user_id,time.time()+8*3600))
        return token

    def _actor(self,c,token):
        row=c.execute('''SELECT a.id,a.username,a.profile,a.stage FROM accounts a JOIN sessions s
                         ON a.id=s.user_id WHERE s.token_hash=? AND s.expires>?''',
                      (_digest(token or ''),time.time())).fetchone()
        if row is None:
            raise AccessError('Reconnectez-vous pour continuer.')
        return dict(row)

    def me(self,token):
        with self.connect() as c:
            account=self._actor(c,token)
        account['profile']=json.loads(account['profile'])
        return account

    def logout(self,token):
        with self.connect() as c:
            c.execute('DELETE FROM sessions WHERE token_hash=?',(_digest(token or ''),))

    def change_password(self,token,current_password,new_password):
        a=self.me(token)
        if not 12<=len(new_password)<=128:
            raise ValueError('Choisissez un mot de passe de 12 à 128 caractères.')
        verified=self.login(a['username'],current_password)
        self.logout(verified)
        salt=secrets.token_hex(16)
        hashed=_hash_password(new_password,salt)
        with self.connect() as c:
            self._actor(c,token)
            c.execute('UPDATE accounts SET password_hash=?,salt=? WHERE id=?',(hashed,salt,a['id']))
            c.execute('DELETE FROM sessions WHERE user_id=?',(a['id'],))
        return self._new_session(a['id'])

    def save_profile(self,token,display_name,favorites,avoided,tags,advance=False):
        categories=set(self.places().category)
        if not display_name.strip() or len(display_name)>60 or len(tags)>300:
            raise ValueError('Vérifiez le prénom et limitez les envies à 300 caractères.')
        if not set(favorites+avoided)<=categories or set(favorites)&set(avoided):
            raise ValueError('Choisissez des catégories distinctes parmi celles proposées.')
        with self.connect() as c:
            a=self._actor(c,token)
            p=json.loads(a['profile'])
            p.update(name=display_name.strip(),preferred_tags=tags.strip(),
                     category_weights=json.dumps({cat:.95 if cat in favorites else .5 for cat in categories},ensure_ascii=False),
                     disliked_categories='|'.join(avoided))
            c.execute('UPDATE accounts SET profile=?,stage=? WHERE id=?',
                      (json.dumps(p,ensure_ascii=False),max(a['stage'],1) if advance else a['stage'],a['id']))

    def finish_onboarding(self,token):
        with self.connect() as c:
            a=self._actor(c,token)
            c.execute('UPDATE accounts SET stage=2 WHERE id=?',(a['id'],))

    def places(self):
        original=load_fes_places()
        with self.connect() as c:
            extra=[json.loads(r[0]) for r in c.execute('SELECT payload FROM extra_places')]
        return pd.concat([original,pd.DataFrame(extra)],ignore_index=True) if extra else original

    def _check_place(self,item):
        if item not in set(self.places().place_id):
            raise ValueError('Lieu inconnu.')

    def record_visit(self,token,item,visit,rating=None):
        self._check_place(item)
        if visit not in ('unknown','visited','unvisited'):
            raise ValueError('Réponse de visite inconnue.')
        if rating is not None and (visit!='visited' or type(rating) is not int or not 1<=rating<=5):
            raise ValueError('Une note de 1 à 5 nécessite une visite déclarée.')
        with self.connect() as c:
            a=self._actor(c,token)
            c.execute('''INSERT INTO feedback(user_id,place_id,visit,rating,updated) VALUES(?,?,?,?,?)
                         ON CONFLICT(user_id,place_id) DO UPDATE SET visit=excluded.visit,
                         rating=excluded.rating,updated=excluded.updated''',(a['id'],item,visit,rating,_now()))

    def set_signal(self,token,item,signal,value):
        if signal not in ('saved','hidden') or type(value) is not bool:
            raise ValueError('Action inconnue.')
        self._check_place(item)
        with self.connect() as c:
            a=self._actor(c,token)
            c.execute(f'''INSERT INTO feedback(user_id,place_id,{signal},updated) VALUES(?,?,?,?)
                          ON CONFLICT(user_id,place_id) DO UPDATE SET {signal}=excluded.{signal},updated=excluded.updated''',
                      (a['id'],item,int(value),_now()))

    def my_feedback(self,token):
        with self.connect() as c:
            a=self._actor(c,token)
            return {r['place_id']:dict(r) for r in c.execute('SELECT * FROM feedback WHERE user_id=?',(a['id'],))}

    def recommendation_data(self,token):
        """Données internes au serveur ; l'interface n'expose pas les avis individuels des autres."""
        with self.connect() as c:
            self._actor(c,token)
            users=[json.loads(r[0]) for r in c.execute('SELECT profile FROM accounts ORDER BY id')]
            rows=[dict(user_id=r['user_id'],place_id=r['place_id'],rating=r['rating'],timestamp=r['updated'],demo_data=False)
                  for r in c.execute("SELECT * FROM feedback WHERE visit='visited' AND rating IS NOT NULL")]
            signals=[dict(r) for r in c.execute('SELECT user_id,place_id,saved,hidden FROM feedback')]
        return (pd.DataFrame(users,columns=REQUIRED['users']),self.places(),
                pd.DataFrame(rows,columns=REQUIRED['ratings']),pd.DataFrame(signals,columns=['user_id','place_id','saved','hidden']))

    def search_people(self,token,query):
        query=query.strip().lower().lstrip('@')
        with self.connect() as c:
            a=self._actor(c,token)
            if len(query)<2:
                return []
            # Recherche par préfixe littéral, pas de joker SQL fourni par le visiteur.
            rows=c.execute('SELECT id,username,profile FROM accounts WHERE id<>? ORDER BY username',(a['id'],))
            return [dict(id=r['id'],username=r['username'],name=json.loads(r['profile'])['name'])
                    for r in rows if r['username'].startswith(query) or r['id']==query][:20]

    def request_friend(self,token,recipient):
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            a=self._actor(c,token)
            if recipient==a['id'] or not c.execute('SELECT 1 FROM accounts WHERE id=?',(recipient,)).fetchone():
                raise ValueError('Choisissez un autre compte existant.')
            previous=c.execute('SELECT status FROM friendships WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)',
                               (a['id'],recipient,recipient,a['id'])).fetchone()
            if previous and previous['status']!='declined':
                raise ValueError('Une demande existe déjà entre vous. Consultez vos invitations.')
            if previous:
                c.execute('DELETE FROM friendships WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)',
                          (a['id'],recipient,recipient,a['id']))
            c.execute("INSERT INTO friendships VALUES (?,?,'pending',?)",(a['id'],recipient,_now()))

    def remove_friend(self,token,other):
        with self.connect() as c:
            a=self._actor(c,token)
            c.execute('DELETE FROM friendships WHERE (sender=? AND recipient=?) OR (sender=? AND recipient=?)',
                      (a['id'],other,other,a['id']))

    def respond_friend(self,token,sender,accept):
        with self.connect() as c:
            a=self._actor(c,token)
            changed=c.execute("UPDATE friendships SET status=? WHERE sender=? AND recipient=? AND status='pending'",
                              ('accepted' if accept else 'declined',sender,a['id'])).rowcount
            if not changed:
                raise AccessError('Cette invitation ne vous est pas destinée ou a déjà été traitée.')

    def friends(self,token):
        with self.connect() as c:
            a=self._actor(c,token)
            result=[]
            for r in c.execute('SELECT * FROM friendships WHERE sender=? OR recipient=?',(a['id'],a['id'])):
                other=r['recipient'] if r['sender']==a['id'] else r['sender']
                person=c.execute('SELECT username,profile FROM accounts WHERE id=?',(other,)).fetchone()
                result.append(dict(id=other,username=person['username'],name=json.loads(person['profile'])['name'],
                                   status=r['status'],incoming=r['recipient']==a['id']))
            return result

    def _group_access(self,c,actor,group_id,owner=False):
        row=c.execute('''SELECT g.* FROM social_groups g JOIN memberships m ON m.group_id=g.id
                         WHERE g.id=? AND m.user_id=? AND m.status='accepted' ''',(group_id,actor)).fetchone()
        if row is None or (owner and row['owner']!=actor):
            raise AccessError('Vous ne pouvez pas modifier ou consulter ce groupe.')
        return dict(row)

    def create_group(self,token,name,invitees):
        if not 1<=len(name.strip())<=80:
            raise ValueError('Donnez un nom au groupe (80 caractères maximum).')
        group_id='grp_'+uuid4().hex
        with self.connect() as c:
            a=self._actor(c,token)
            for other in set(invitees):
                self._check_friend(c,a['id'],other)
            c.execute('INSERT INTO social_groups VALUES (?,?,?,?)',(group_id,a['id'],name.strip(),_now()))
            c.execute("INSERT INTO memberships VALUES (?,?,'accepted')",(group_id,a['id']))
            for other in set(invitees):
                c.execute("INSERT INTO memberships VALUES (?,?,'invited')",(group_id,other))
        return group_id

    def _check_friend(self,c,actor,other):
        if not c.execute("""SELECT 1 FROM friendships WHERE status='accepted' AND
                            ((sender=? AND recipient=?) OR (sender=? AND recipient=?))""",
                         (actor,other,other,actor)).fetchone():
            raise AccessError('Seuls vos amis ayant accepté votre demande peuvent être invités.')

    def invite_group(self,token,group_id,other):
        with self.connect() as c:
            a=self._actor(c,token)
            self._group_access(c,a['id'],group_id,owner=True)
            self._check_friend(c,a['id'],other)
            if c.execute('SELECT 1 FROM memberships WHERE group_id=? AND user_id=?',(group_id,other)).fetchone():
                raise ValueError('Cette personne a déjà reçu une invitation à ce groupe.')
            c.execute("INSERT INTO memberships VALUES (?,?,'invited')",(group_id,other))

    def respond_group(self,token,group_id,accept):
        with self.connect() as c:
            a=self._actor(c,token)
            if not c.execute("UPDATE memberships SET status=? WHERE group_id=? AND user_id=? AND status='invited'",
                             ('accepted' if accept else 'declined',group_id,a['id'])).rowcount:
                raise AccessError('Invitation au groupe indisponible.')

    def group_invitations(self,token):
        with self.connect() as c:
            a=self._actor(c,token)
            return [dict(r) for r in c.execute('''SELECT g.id,g.name,a.username FROM memberships m
                     JOIN social_groups g ON g.id=m.group_id JOIN accounts a ON a.id=g.owner
                     WHERE m.user_id=? AND m.status='invited' ''',(a['id'],))]

    def groups(self,token):
        with self.connect() as c:
            a=self._actor(c,token)
            return [dict(r) for r in c.execute('''SELECT g.* FROM social_groups g JOIN memberships m ON m.group_id=g.id
                      WHERE m.user_id=? AND m.status='accepted' ORDER BY g.created''',(a['id'],))]

    def group_members(self,token,group_id):
        with self.connect() as c:
            a=self._actor(c,token)
            self._group_access(c,a['id'],group_id)
            return [dict(id=r['id'],username=r['username'],name=json.loads(r['profile'])['name'],status=r['status'])
                    for r in c.execute('''SELECT a.id,a.username,a.profile,m.status FROM accounts a JOIN memberships m
                                          ON m.user_id=a.id WHERE m.group_id=? ORDER BY a.username''',(group_id,))]

    def leave_group(self,token,group_id):
        with self.connect() as c:
            a=self._actor(c,token)
            g=self._group_access(c,a['id'],group_id)
            if g['owner']==a['id']:
                raise ValueError('Le créateur reste membre du groupe dans cette version.')
            c.execute("UPDATE memberships SET status='declined' WHERE group_id=? AND user_id=?",(group_id,a['id']))

    def save_plan(self,token,group_id,title,scheduled,notes,items,expected_members):
        if not title.strip() or len(title)>100 or len(notes)>1000:
            raise ValueError('Indiquez un titre (100 caractères) et une note de 1 000 caractères maximum.')
        when=datetime.fromisoformat(scheduled)
        if when.tzinfo is None or when<=datetime.now(timezone.utc):
            raise ValueError('Choisissez un rendez-vous futur avec son fuseau horaire.')
        if len(items) not in (3,4) or len(set(items))!=len(items) or not set(items)<=set(self.places().place_id):
            raise ValueError('Le programme doit contenir trois ou quatre lieux distincts du catalogue.')
        plan_id='plan_'+uuid4().hex
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            a=self._actor(c,token)
            self._group_access(c,a['id'],group_id)
            current={r[0] for r in c.execute("SELECT user_id FROM memberships WHERE group_id=? AND status='accepted'",(group_id,))}
            if current!=set(expected_members):
                raise ValueError('Le groupe a changé. Recalculez une sortie pour ses membres actuels.')
            duplicate=c.execute('''SELECT id FROM plans WHERE group_id=? AND author=? AND title=?
                                   AND scheduled=? AND notes=? AND items=?''',
                                (group_id,a['id'],title.strip(),scheduled,notes.strip(),json.dumps(items))).fetchone()
            if duplicate:
                return duplicate['id']
            c.execute('INSERT INTO plans VALUES (?,?,?,?,?,?,?,?)',
                      (plan_id,group_id,a['id'],title.strip(),scheduled,notes.strip(),json.dumps(items),_now()))
        return plan_id

    def plans(self,token,group_id):
        with self.connect() as c:
            a=self._actor(c,token)
            self._group_access(c,a['id'],group_id)
            rows=[]
            for row in c.execute('SELECT * FROM plans WHERE group_id=? ORDER BY created DESC',(group_id,)):
                plan=dict(row)
                plan['items']=json.loads(plan['items'])
                plan['attendance']=[dict(r) for r in c.execute('''SELECT a.username,t.answer FROM attendance t
                    JOIN accounts a ON a.id=t.user_id JOIN memberships m ON m.user_id=t.user_id
                    WHERE t.plan_id=? AND m.group_id=? AND m.status='accepted' ''',(plan['id'],group_id))]
                rows.append(plan)
            return rows

    def rsvp(self,token,plan_id,answer):
        if answer not in ('yes','maybe','no'):
            raise ValueError('Réponse inconnue.')
        with self.connect() as c:
            a=self._actor(c,token)
            plan=c.execute('SELECT group_id FROM plans WHERE id=?',(plan_id,)).fetchone()
            if plan is None:
                raise AccessError('Sortie inconnue.')
            self._group_access(c,a['id'],plan['group_id'])
            c.execute('INSERT OR REPLACE INTO attendance VALUES (?,?,?)',(plan_id,a['id'],answer))

    def suggest_place(self,token,name,category,address,source):
        if not name.strip() or len(name)>100 or not address.strip() or len(address)>300:
            raise ValueError('Indiquez un nom et une adresse à Fès.')
        if category not in set(self.places().category) or not re.match(r'^https?://[^\s]+$',source) or len(source)>1000:
            raise ValueError('Choisissez une catégorie et un lien public vers le lieu.')
        with self.connect() as c:
            a=self._actor(c,token)
            c.execute('INSERT INTO suggestions VALUES (?,?,?,\'pending\',?)',
                      ('suggest_'+uuid4().hex,a['id'],json.dumps(dict(name=name.strip(),category=category,address=address.strip(),source_url=source),ensure_ascii=False),_now()))

    def my_suggestions(self,token):
        with self.connect() as c:
            a=self._actor(c,token)
            return [dict(id=r['id'],status=r['status'],**json.loads(r['payload']))
                    for r in c.execute('SELECT * FROM suggestions WHERE author=?',(a['id'],))]

    def approve_suggestion_local(self,suggestion_id,place):
        """Administration locale seulement, jamais exposée dans l'interface utilisateur."""
        checked=validate_frame(pd.DataFrame([place]),'places').iloc[0].to_dict()
        if checked['demo_data'] or not checked.get('source_url') or pd.isna(checked['latitude']) or pd.isna(checked['longitude']):
            raise ValueError('Un lieu vérifié et ses coordonnées sont nécessaires.')
        if checked['place_id'] in set(self.places().place_id):
            raise ValueError('Identifiant de lieu déjà utilisé.')
        with self.connect() as c:
            if not c.execute("SELECT 1 FROM suggestions WHERE id=? AND status='pending'",(suggestion_id,)).fetchone():
                raise ValueError('Proposition inconnue ou déjà traitée.')
            payload=pd.DataFrame([checked]).to_json(orient='records',force_ascii=False)
            c.execute('INSERT INTO extra_places VALUES (?,?)',(checked['place_id'],json.dumps(json.loads(payload)[0],ensure_ascii=False)))
            c.execute("UPDATE suggestions SET status='approved' WHERE id=?",(suggestion_id,))
