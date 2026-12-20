"""Prépare les lieux et télécharge leurs photos ; jamais exécuté au lancement de l'app.

Les niveaux de budget et durées sont des hypothèses de planification, pas des tarifs.
Les identités, coordonnées et photos ont leurs sources séparées dans le catalogue.
"""
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import json
from pathlib import Path
import re
import time

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/fes'
PHOTO_DIR = ROOT / 'src/ui/assets/fes'

# titre de source | nom français | catégorie | durée indicative | niveau indicatif | description | mots-clés
CURATED = '''Cafe Clock|Café Clock|Café|50|2|Une pause dans une maison de la médina, où se rencontrent cuisine, musique et échanges culturels.|café convivial cuisine musique culture
Fez Cafe|Fez Café — Jardin des Biehn|Restaurant|75|3|Une table au milieu de la verdure du Jardin des Biehn, dans le quartier du Douh.|gastronomie jardin calme convivial
Bab Bou Jeloud|Bab Boujloud|Culture|20|1|La porte aux faïences bleues et vertes ouvre la balade vers les ruelles de Fès el-Bali.|architecture patrimoine promenade médina
Dar Batha|Musée Al Batha des arts de l’Islam|Musée|60|2|Un ancien palais accueille les arts de l’Islam : céramique, bois, textiles et savoir-faire marocains.|histoire art artisanat découverte
Bou Inania Madrasa|Médersa Bou Inania|Culture|40|2|Bois sculpté, zelliges et stucs composent le décor de cette médersa mérinide près de Talaa Kebira.|architecture histoire art zellige
Chouara Tannery|Tannerie Chouara|Insolite|35|1|Les bassins de teinture dessinent l’un des paysages artisanaux les plus reconnaissables de la médina.|artisanat cuir découverte original
Jnan Sbil Gardens|Jardin Jnan Sbil|Parc|45|1|Des allées plantées, des bassins et un lac pour une parenthèse verte entre les deux anciennes villes de Fès.|nature calme promenade jardin
Funduq al-Najjarin|Musée Nejjarine des arts et métiers du bois|Musée|50|2|Un fondouk restauré, sa cour à galeries et des collections consacrées au travail du bois.|art histoire bois artisanat
Al-Attarine Madrasa|Médersa Al Attarine|Culture|35|2|À côté d’Al Quaraouiyine, une cour richement décorée dévoile l’art des bâtisseurs mérinides.|architecture zellige histoire art
Place Seffarine|Place Seffarine|Insolite|25|1|Une place de la médina associée au travail des dinandiers et à leurs objets de cuivre et de laiton.|artisanat cuivre découverte convivial
Borj Nord|Borj Nord — Musée des armes|Musée|50|2|Une forteresse saadienne sur les hauteurs de Fès, connue pour son musée consacré aux armes.|histoire panorama musée forteresse
Borj Sud|Borj Sud|Culture|30|1|Un fort saadien sur la colline sud, avec un point de vue sur les toits de la médina.|panorama histoire promenade photographie
Marinid Tombs|Tombeaux des Mérinides|Culture|35|1|Les vestiges de tombeaux dominent Fès el-Bali et offrent une lecture panoramique de la vieille ville.|panorama histoire promenade photographie
Royal Palace of Fez|Palais royal de Fès — portes de Dar El Makhzen|Culture|20|1|Les portes monumentales du palais royal se découvrent depuis la place des Alaouites, à Fès el-Jdid.|architecture portes patrimoine photographie
Ibn Danan Synagogue|Synagogue Ibn Danan|Culture|30|2|Dans le Mellah, cette synagogue historique témoigne du patrimoine juif de Fès.|histoire patrimoine mellah découverte
Cherratine Madrasa|Médersa Cherratine|Culture|35|2|Une médersa du XVIIe siècle dont les galeries et anciennes chambres s’organisent autour d’une cour.|architecture histoire bois découverte
Sahrij Madrasa|Médersa Sahrij|Culture|35|2|Dans le quartier des Andalous, une cour et son bassin central donnent son caractère à cette médersa.|architecture bassin zellige histoire
Saffarin Madrasa|Médersa Seffarine|Culture|20|1|Près de la place des dinandiers, cette ancienne médersa compte parmi les premières fondations mérinides de Fès.|histoire patrimoine architecture
Mesbahiyya Madrasa|Médersa Mesbahia|Culture|20|1|Une médersa mérinide voisine d’Al Quaraouiyine, au cœur du patrimoine architectural de la médina.|histoire architecture patrimoine
University of al-Qarawiyyin|Al Quaraouiyine|Culture|25|1|Un grand ensemble religieux et savant au cœur de la médina, reconnaissable à ses toits de tuiles vertes.|histoire patrimoine architecture savoir
Mosque of the Andalusians|Mosquée des Andalous|Culture|20|1|Son portail monumental marque le quartier des Andalous, sur la rive orientale de la médina.|architecture histoire patrimoine andalous
Zawiya of Moulay Idris II|Zaouïa Moulay Idriss II|Culture|20|1|Un sanctuaire majeur de la médina, lié à la mémoire de Moulay Idriss II et à l’histoire de Fès.|histoire patrimoine médina architecture
Zawiya of Sidi Ahmed al-Tijani|Zaouïa Sidi Ahmed Tijani|Culture|20|1|Un sanctuaire du quartier de Blida, associé au fondateur de la confrérie tijane.|histoire patrimoine architecture blida
Sidi Moussa Tannery|Tannerie Sidi Moussa|Insolite|25|1|Une autre tannerie historique de Fès, nichée dans le tissu dense de la médina.|artisanat cuir découverte original
Bab Guissa|Bab Guissa|Culture|15|1|Une porte historique au nord de Fès el-Bali, sur le chemin des hauteurs de la médina.|portes patrimoine promenade histoire
Bab Ftouh|Bab Ftouh|Culture|15|1|Cette grande porte marque l’accès sud-est de Fès el-Bali, près du quartier des Andalous.|portes patrimoine promenade histoire
Bab Semmarine|Bab Semmarine|Culture|15|1|Une porte voûtée de Fès el-Jdid, au passage entre le Mellah et les rues de l’ancienne ville.|portes architecture mellah promenade
Bab Dekkakin|Bab Dekkakin|Culture|15|1|Les arches de cette porte monumentale rythment la place du Vieux Méchouar à Fès el-Jdid.|portes architecture histoire promenade
Bab al-Amer|Bab Al Amer|Culture|15|1|Une porte historique à l’extrémité occidentale du Mellah de Fès.|portes histoire mellah promenade
Bab Mahrouk|Bab Mahrouk|Culture|15|1|Une porte almohade à l’ouest de la médina, près de la place Boujloud.|portes patrimoine histoire promenade
Dar al-Magana|Dar Al Magana — l’horloge hydraulique|Insolite|15|1|Face à Bou Inania, la façade conserve les supports de bois d’une ancienne horloge hydraulique.|histoire original architecture découverte
Dar Adiyel|Dar Adiyel|Culture|30|1|Une demeure historique de la médina, devenue un lieu lié à l’enseignement de la musique traditionnelle.|musique architecture art patrimoine
Mnebhi Palace|Palais Mnebhi|Culture|30|2|Un palais du début du XXe siècle, connu pour son décor ouvragé et ses salons de réception.|architecture histoire art palais
Dar Glaoui|Palais El Glaoui|Culture|35|2|Une demeure palatiale de Fès dont les cours et les décors racontent l’architecture résidentielle de la ville.|architecture histoire art palais
R'cif Mosque|Place R’cif et sa mosquée|Culture|20|1|Une grande place de la médina au pied du minaret de R’cif, pour observer la vie du quartier.|promenade architecture médina convivial'''

OVERRIDES = {
    'Borj Nord': 'Borj Nord DSCF2747.jpg',
    'Cherratine Madrasa': 'Cherratine DSCF6052.jpg',
    'Dar Adiyel': 'MoroccoFez, Dar Adiyel.jpg',
    'Mesbahiyya Madrasa': 'المدرسة المصباحية، فاس (89177).jpg',
}
OFFICIAL = {
    'Cafe Clock': dict(
        source_url='https://www.cafeclock.com/fez-gallery',
        latitude=34.06256, longitude=-4.98323,
        coordinates_source='https://www.openstreetmap.org/node/2237379907',
        photo_url='https://images.squarespace-cdn.com/content/v1/68540d8ab40bdc503ccb7020/0f62ef30-f91d-4bac-993d-e6227e014324/088A5839.jpeg?format=1000w',
        photo_credit='Café Clock — galerie officielle de Fès'),
    'Fez Cafe': dict(
        source_url='https://jardindesbiehn.com/le-restaurant-fez-cafe-au-jardin-des-biehn/',
        latitude=34.06205263878898, longitude=-4.978128738623048,
        coordinates_source='https://jardindesbiehn.com/contact-acces-au-jardin-des-biehn/',
        photo_url='https://jardindesbiehn.com/wp-content/uploads/2026/03/riad-luxe-fes-accueil-jardin-des-biehn-fez-cafe-smart-2026.jpg',
        photo_credit='Le Jardin des Biehn — galerie officielle du Fez Café'),
}


def clean(text):
    return ' '.join(unescape(re.sub('<[^>]+>', ' ', text)).split())


def fetch(url, **kwargs):
    for attempt in range(3):
        response = requests.get(url,headers={'User-Agent':'CitymindAcademic/1.0 (local educational catalogue)'},
                                timeout=50,**kwargs)
        if response.status_code not in (429,502,503,504):
            response.raise_for_status()
            return response
        time.sleep(2 * (attempt+1))
    response.raise_for_status()


def main():
    PHOTO_DIR.mkdir(parents=True,exist_ok=True)
    old_path = OUT/'places.json'
    old = {r['place_id']:r for r in json.loads(old_path.read_text(encoding='utf-8'))} if old_path.exists() else {}
    pages = {p['title']:p for p in json.loads((OUT/'sources/wikipedia.json').read_text(encoding='utf-8'))['query']['pages'].values()}
    commons = json.loads((OUT/'sources/commons.json').read_text(encoding='utf-8'))['query']['pages']
    extras = fetch('https://commons.wikimedia.org/w/api.php',params={
        'action':'query','format':'json','titles':'|'.join('File:'+f for f in OVERRIDES.values()),
        'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':960}).json()
    (OUT/'sources/commons-curated.json').write_text(json.dumps(extras,ensure_ascii=False,indent=2),encoding='utf-8')
    commons.update(extras['query']['pages'])
    images = {p['title'].replace('_',' '):p['imageinfo'][0] for p in commons.values() if 'imageinfo' in p}
    records = []
    for n,line in enumerate(CURATED.splitlines(),1):
        title,name,category,duration,price,description,tags = line.split('|')
        row = dict(place_id=f'p{n:02}',name=name,category=category,description=description,tags=tags,
                   average_duration=int(duration),price_level=int(price),demo_data=False,city='Fès',
                   planning_estimate=True,experience_type='pause' if category in ('Café','Restaurant','Parc') else 'découverte',
                   source_checked='2026-12-05',photo_path=f'src/ui/assets/fes/p{n:02}.jpg')
        if title in OFFICIAL:
            row.update(OFFICIAL[title])
            row.update(photo_source=row['source_url'],photo_license='Site officiel',photo_license_url='',
                       visit_note='Horaires, carte et accueil du groupe à vérifier auprès de l’établissement.')
        else:
            page = pages[title]
            coord = page.get('coordinates',[{'lat':34.062562,'lon':-4.976045}])[0]
            assert 'coordinates' in page or title=='Dar Adiyel'
            info = images['File:'+OVERRIDES.get(title,page['pageimage']).replace('_',' ')]
            meta = info['extmetadata']
            row.update(latitude=coord['lat'],longitude=coord['lon'],source_url=page['fullurl'],
                       coordinates_source='https://www.wikidata.org/wiki/Q96375951' if title=='Dar Adiyel' else page['fullurl'],
                       photo_url=info.get('thumburl',info['url']),photo_source=info['descriptionurl'],
                       photo_credit=clean(meta.get('Artist',{}).get('value','Wikimedia Commons')),
                       photo_license=clean(meta.get('LicenseShortName',{}).get('value','Voir la source')),
                       photo_license_url=meta.get('LicenseUrl',{}).get('value',''),
                       visit_note='Durée proposée pour la balade ; horaires et accès à vérifier avant la visite.')
            if title in {'University of al-Qarawiyyin','Mosque of the Andalusians','Zawiya of Moulay Idris II',
                         'Zawiya of Sidi Ahmed al-Tijani',"R'cif Mosque"}:
                row['visit_note']='Étape extérieure : l’accès aux espaces religieux est soumis aux règles du lieu.'
            if title == 'Royal Palace of Fez':
                row['visit_note']='Observation des portes depuis la place publique. Le palais ne se visite pas.'
            if title in {'Saffarin Madrasa','Mesbahiyya Madrasa','Dar Adiyel','Dar Glaoui','Mnebhi Palace'}:
                row['visit_note']='Repérage extérieur prévu. Confirmez l’accès intérieur auprès du lieu avant de vous déplacer.'
            if title in {'Chouara Tannery','Sidi Moussa Tannery'}:
                row['visit_note']='Vue depuis les terrasses alentour ; conditions d’accès à convenir sur place. Odeurs de tannerie possibles.'
            if title == 'Borj Sud':
                row['visit_note']='Étape de panorama à l’extérieur du fort ; accès intérieur non prévu.'
            if title == 'Dar Batha':
                row['source_url']='https://www.fnm.ma/museums/44'
        records.append(row)

    def download(row):
        path = ROOT / row['photo_path']
        if not path.exists() or old.get(row['place_id'],{}).get('photo_url') != row['photo_url']:
            response=fetch(row['photo_url'])
            if not response.headers.get('content-type','').startswith('image/'):
                raise ValueError(f'Réponse non image : {row["name"]}')
            path.write_bytes(response.content)
        print(row['place_id'],row['name'],path.stat().st_size,flush=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(download,records))
    (OUT/'places.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'{len(records)} lieux et photos prêts.')


if __name__ == '__main__':
    main()
