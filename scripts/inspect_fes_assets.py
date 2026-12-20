"""Inspection ponctuelle des sources du catalogue (outil de maintenance)."""
import json
from html.parser import HTMLParser
from pathlib import Path
import requests


class Images(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            d = dict(attrs)
            url = d.get('data-src') or d.get('src', '')
            if 'squarespace' in url or 'wp-content/uploads' in url:
                print(d.get('alt', ''), url)


def main():
    session = requests.Session()
    session.headers['User-Agent'] = 'CitymindAcademic/1.0 (local educational catalogue)'
    for url in ['https://www.cafeclock.com/fez-gallery',
                'https://jardindesbiehn.com/le-restaurant-fez-cafe-au-jardin-des-biehn/']:
        print(url)
        response = session.get(url, timeout=40)
        response.raise_for_status()
        Images().feed(response.text)
    for category in ['Cherratine Madrasa', 'Mesbahiyya Madrasa']:
        r = session.get('https://commons.wikimedia.org/w/api.php', params={
            'action':'query','format':'json','list':'categorymembers',
            'cmtitle':'Category:'+category,'cmlimit':50,'cmtype':'file'},timeout=40)
        print(category, r.json())
    r = session.get('https://en.wikipedia.org/w/api.php',params={
        'action':'query','format':'json','titles':'Dar Adiyel','prop':'pageprops'},timeout=40)
    for p in r.json()['query']['pages'].values():
        entity=p['pageprops']['wikibase_item']
        data=session.get('https://www.wikidata.org/w/api.php',params={
            'action':'wbgetentities','format':'json','ids':entity,'props':'claims'},timeout=40).json()
        Path('data/fes/sources/adiyel-coordinates.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        print(entity,data['entities'][entity]['claims'].get('P625'))


if __name__=='__main__':
    main()
