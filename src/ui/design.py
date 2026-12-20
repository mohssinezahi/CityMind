"""Identité visuelle et composants de présentation, sans logique de recommandation."""
from html import escape
from pathlib import Path
import base64
from functools import lru_cache
from urllib.parse import urlsplit

import streamlit as st

CATEGORIES = {
    'Café': ('☕', '#F7D7BC', 'Une pause qui fait du bien'),
    'Restaurant': ('◒', '#EBC9CB', 'Autour d’une bonne table'),
    'Librairie': ('▤', '#D9D2F1', 'Se perdre entre les pages'),
    'Musée': ('▥', '#CFE4E0', 'Un peu de curiosité'),
    'Culture': ('✳', '#EFD4AA', 'Faire le plein d’inspiration'),
    'Insolite': ('✦', '#CED8F4', 'Sortir des habitudes'),
    'Parc': ('♧', '#D6E3BE', 'Prendre un grand bol d’air'),
}


def inject_style():
    css = (Path(__file__).parent/'assets'/'style.css').read_text(encoding='utf-8')
    st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)


def name(value):
    return str(value).replace(' (démo)', '').replace(' · démo', '')


def navigate(page):
    st.session_state['experience_page'] = page


def svg_uri(svg):
    return 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode()


def scene(category):
    """Illustrations vectorielles décoratives ; ne représentent pas les lieux réels."""
    _, color, _ = CATEGORIES.get(category, ('✦', '#D8DFE8', 'À découvrir'))
    drawings = {
        'Café': '<path d="M120 90h88v42a40 40 0 0 1-80 0z" fill="#FFF9F0"/><path d="M208 96h12a22 22 0 0 1 0 44h-15" fill="none" stroke="#FFF9F0" stroke-width="12"/><path d="M108 172h122" stroke="#805744" stroke-width="6" stroke-linecap="round"/><path d="M148 68q-14-15 0-28m31 28q-14-15 0-28" fill="none" stroke="#AC7560" stroke-width="5" stroke-linecap="round"/>',
        'Restaurant': '<circle cx="171" cy="116" r="58" fill="#FFF9F0"/><circle cx="171" cy="116" r="39" fill="none" stroke="#D5A4A4" stroke-width="3"/><path d="M86 65v40m-10-40v25q10 24 20 0V65m-10 40v70M253 65q-23 30 0 48v62" fill="none" stroke="#785053" stroke-width="5" stroke-linecap="round"/><path d="M151 126q12-42 39-30-3 36-39 30" fill="#81976F"/>',
        'Librairie': '<path d="M97 78q38-13 74 7v91q-36-20-74-7z" fill="#FFFAEC"/><path d="M171 85q36-20 74-7v91q-38-13-74 7z" fill="#F4ECD8"/><path d="M171 86v89m-60-75 42 6m-42 12 42 6m-42 12 34 5m33-35 42-6m-42 24 42-6m-42 24 34-6" stroke="#9184B3" stroke-width="3"/><path d="M217 76v39l-8-5-8 8V77" fill="#D58770"/>',
        'Musée': '<path d="m92 84 80-45 80 45z" fill="#688A83"/><path d="M102 89h140v13H102zM96 170h151v14H96z" fill="#FFF9EB"/><path d="M119 107v57m35-57v57m35-57v57m35-57v57" stroke="#FFF9EB" stroke-width="15"/><circle cx="171" cy="70" r="9" fill="#E2ECE3"/>',
        'Culture': '<path d="M111 58h101v89q-50 48-101 0z" fill="#FFF6E3"/><path d="M132 96q11-12 22 0m15 0q11-12 22 0m-54 33q25 29 49 0" stroke="#A27544" stroke-width="5" fill="none" stroke-linecap="round"/><path d="m229 58 6 17 18 1-14 11 4 18-15-10-15 10 4-18-14-11 18-1z" fill="#CB8056"/>',
        'Insolite': '<path d="m172 38 22 48 52 7-38 37 9 53-45-25-46 25 9-53-37-37 52-7z" fill="#FFF6E2"/><path d="m172 73 12 28 31 4-23 22 6 31-26-15-27 15 5-31-22-22 31-4z" fill="#8A93C1"/><circle cx="84" cy="57" r="7" fill="#9AA7CF"/><circle cx="263" cy="155" r="10" fill="#9AA7CF"/>',
        'Parc': '<path d="M171 100v86m0-40-27-23m27 6 28-26" stroke="#77866C" stroke-width="7" stroke-linecap="round"/><circle cx="147" cy="90" r="34" fill="#93AD82"/><circle cx="190" cy="83" r="38" fill="#7F9B70"/><circle cx="169" cy="54" r="32" fill="#A7BE94"/><path d="M117 186h109" stroke="#7D916F" stroke-width="5" stroke-linecap="round"/>',
    }
    return svg_uri(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 340 215"><rect width="340" height="215" fill="{color}"/><circle cx="294" cy="28" r="72" fill="#fff" opacity=".18"/><circle cx="36" cy="193" r="58" fill="#fff" opacity=".2"/>{drawings.get(category,drawings["Insolite"])}</svg>')


def city_art():
    return svg_uri((Path(__file__).parent/'assets'/'city.svg').read_text(encoding='utf-8'))


@lru_cache(maxsize=64)
def _local_photo(relative):
    root = Path(__file__).resolve().parents[2]
    allowed = (Path(__file__).parent/'assets/fes').resolve()
    path = (root/relative).resolve()
    if not path.is_relative_to(allowed) or path.suffix.lower() not in ('.jpg','.jpeg','.png','.webp') or not path.is_file():
        return None
    mime = 'jpeg' if path.suffix.lower() in ('.jpg','.jpeg') else path.suffix[1:].lower()
    return f'data:image/{mime};base64,'+base64.b64encode(path.read_bytes()).decode()


def place_image(row):
    path = row.get('photo_path')
    photo = _local_photo(path) if isinstance(path,str) and path else None
    return photo or scene(row['category'])


def image_alt(row):
    path = row.get('photo_path')
    if isinstance(path,str) and path and _local_photo(path):
        return f'Photo de {row["name"]}'
    return f'Illustration décorative : {row["category"]}'


def _source_link(label, url):
    if isinstance(url,str) and urlsplit(url).scheme in ('https','http'):
        return f'<a href="{escape(url,quote=True)}" target="_blank" rel="noopener noreferrer">{escape(label)}</a>'
    return escape(label)


def photo_credit(row):
    """Crédit discret, disponible partout où la photo est présentée."""
    credit = row.get('photo_credit')
    if not isinstance(credit,str) or not credit:
        return ''
    source = _source_link(credit,row.get('photo_source'))
    license_name = row.get('photo_license','')
    license_link = _source_link(license_name,row.get('photo_license_url')) if isinstance(license_name,str) else ''
    return f'<div class="cm-photo-credit">Photo : {source} · {license_link}</div>'


def place_details(row):
    note = row.get('visit_note')
    if isinstance(note,str) and note:
        st.caption(note)
    if row.get('planning_estimate',False) == True:
        st.caption('Budget et durée indicatifs pour préparer la sortie ; ce ne sont pas des tarifs vérifiés.')
    source = row.get('source_url')
    if isinstance(source,str) and source:
        st.markdown(_source_link('Consulter la fiche du lieu ↗',source),unsafe_allow_html=True)


def eyebrow(text):
    st.markdown(f'<div class="cm-eyebrow">{escape(text)}</div>', unsafe_allow_html=True)


def heading(kicker, title, subtitle):
    eyebrow(kicker)
    st.title(title)
    st.markdown(f'<p class="cm-lead">{escape(subtitle)}</p>', unsafe_allow_html=True)


def place_card(row, reason=None):
    category = str(row['category'])
    icon, color, _ = CATEGORIES.get(category, ('✦', '#E6DFD1', ''))
    demo = '<span class="cm-demo">Lieu fictif</span>' if bool(row.get('demo_data',False)) else ''
    price = ['Petit budget','Budget doux','Budget confort','Budget élevé'][int(row['price_level'])-1]
    st.markdown(f'''<article class="cm-place">
<div class="cm-place-image"><img src="{place_image(row)}" alt="{escape(image_alt(row))}" loading="lazy"/>{demo}</div>
<div class="cm-place-body"><span class="cm-tag">{icon} {escape(category)}</span>
<h3>{escape(str(row['name']))}</h3><p>{escape(str(row['description']))}</p>
<div class="cm-place-meta"><span>◷ ~ {int(row['average_duration'])} min</span><span>{price} <small>indicatif</small></span></div>
{f'<div class="cm-reason">✦ {escape(reason)}</div>' if reason else ''}{photo_credit(row)}</div></article>''', unsafe_allow_html=True)


def member_badges(members, users):
    indexed = users.set_index('user_id')
    parts = []
    for i, member in enumerate(members):
        label = name(indexed.at[member,'name'])
        parts.append(f'<span class="cm-person"><b style="background:{list(CATEGORIES.values())[i%7][1]}">{escape(label[:1])}</b>{escape(label)}</span>')
    st.markdown('<div class="cm-people">'+''.join(parts)+'</div>', unsafe_allow_html=True)


def empty_state(title, body):
    st.markdown(f'<div class="cm-empty"><span>✦</span><h3>{escape(title)}</h3><p>{escape(body)}</p></div>',unsafe_allow_html=True)
