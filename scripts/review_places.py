"""Validation locale des adresses proposées ; aucun rôle administrateur public.

python -m scripts.review_places list
python -m scripts.review_places approve SUGGESTION_ID verified_place.json
Le fichier JSON doit contenir les champs places de la documentation du projet.
"""
import argparse
import json
import os
from pathlib import Path

from src.data.community import CommunityStore


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',default=os.environ.get('CITYMIND_COMMUNITY_DB','data/community.sqlite'))
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('list')
    approve=sub.add_parser('approve')
    approve.add_argument('suggestion_id')
    approve.add_argument('verified_json',type=Path)
    args=parser.parse_args()
    store=CommunityStore(args.db)
    if args.command=='list':
        with store.connect() as c:
            rows=[dict(r) for r in c.execute("SELECT id,payload,created FROM suggestions WHERE status='pending'")]
        print(json.dumps(rows,ensure_ascii=False,indent=2))
    else:
        place=json.loads(args.verified_json.read_text(encoding='utf-8'))
        store.approve_suggestion_local(args.suggestion_id,place)
        print('Lieu ajouté au catalogue. Aucun avis généré.')


if __name__=='__main__':
    main()
