"""Collecte de métadonnées publiques pour préparer le catalogue de Fès.

Outil de maintenance uniquement ; l'application ne dépend pas d'un accès réseau.
"""
import json
from pathlib import Path
import requests

TITLES = [
    'Bab Bou Jeloud', 'Bou Inania Madrasa', 'Al-Attarine Madrasa', 'Cherratine Madrasa',
    'Sahrij Madrasa', 'Saffarin Madrasa', 'Mesbahiyya Madrasa', 'Dar Batha',
    'Funduq al-Najjariyyin', 'Borj Nord', 'Borj Sud', 'Marinid Tombs', 'Jnan Sbil Gardens',
    'Dar al-Makhzen (Fez)', 'Ibn Danan Synagogue', 'Al-Fassiyine Synagogue',
    'Zawiya of Moulay Idris II', 'University of al-Qarawiyyin', 'Mosque of the Andalusians',
    'Chouara Tannery', 'Sidi Moussa Tannery', 'Place Seffarine', 'Bab Guissa', 'Bab Ftouh',
    'Bab Semmarine', 'Bab Dekkakin', 'Bab al-Amer', 'Bab Mahrouk', 'Dar al-Magana',
    'Dar Adiyel', 'Mnebhi Palace', 'Dar Glaoui', "R'cif Mosque", 'Zawiya of Sidi Ahmed al-Tijani',
    'Cafe Clock',
]


def main():
    out=Path('data/fes/sources')
    out.mkdir(parents=True,exist_ok=True)
    session=requests.Session()
    session.headers['User-Agent']='CitymindAcademic/1.0 (local educational catalogue)'
    response=session.get('https://en.wikipedia.org/w/api.php',params={
        'action':'query','format':'json','titles':'|'.join(TITLES),'redirects':1,
        'prop':'coordinates|pageimages|extracts|info','pithumbsize':960,'colimit':'max','exintro':1,
        'explaintext':1,'inprop':'url'},timeout=40)
    response.raise_for_status()
    data=response.json()
    (out/'wikipedia.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    for page in data['query']['pages'].values():
        print(page['title'],page.get('coordinates'),page.get('pageimage'),'MISSING' if 'missing' in page else '',flush=True)
    files=['File:'+p['pageimage'] for p in data['query']['pages'].values() if 'pageimage' in p]
    result=session.get('https://commons.wikimedia.org/w/api.php',params={
        'action':'query','format':'json','titles':'|'.join(files),'prop':'imageinfo',
        'iiprop':'url|extmetadata','iiurlwidth':960},timeout=40)
    result.raise_for_status()
    (out/'commons.json').write_text(json.dumps(result.json(),ensure_ascii=False,indent=2),encoding='utf-8')
    for p in result.json()['query']['pages'].values():
        meta=p.get('imageinfo',[{}])[0].get('extmetadata',{})
        print(p['title'],meta.get('ImageDescription',{}).get('value','')[:300])


if __name__=='__main__':
    main()
