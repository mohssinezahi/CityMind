"""Contrôle visuel facultatif : nécessite Playwright et un Chrome/Edge installé.

Lancer le serveur, puis : python -m scripts.check_ui
Ne modifie pas les profils, groupes ou notes de la base.
"""
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect


def main():
    root = Path(__file__).resolve().parents[1]
    screenshots = root/'docs'/'screenshots'
    screenshots.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        executable = next((p for p in [Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),
            Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')] if p.exists()),None)
        browser = playwright.chromium.launch(headless=True,executable_path=str(executable) if executable else None)
        page = browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
        page.goto('http://127.0.0.1:8501')
        page.get_by_role('button',name='Explorer la démonstration',exact=True).click()
        page.get_by_role('button',name='Composer ma sortie →',exact=True).wait_for(timeout=60000)
        page.locator('.cm-hero-photo img').wait_for()
        assert page.locator('.cm-hero-photo img').evaluate('(img) => img.complete && img.naturalWidth > 500')
        page.screenshot(path=str(screenshots/'accueil-desktop.png'),full_page=True,animations='disabled')
        page.get_by_role('button',name='Explorer les lieux',exact=True).click()
        page.get_by_role('button',name='♡ Garder cette idée').first.wait_for()
        photos = page.locator('.cm-place-image img')
        photos.last.scroll_into_view_if_needed()
        page.wait_for_function('Array.from(document.querySelectorAll(".cm-place-image img")).every(img => img.complete && img.naturalWidth > 300)')
        assert photos.count()==9
        assert all(a.startswith('Photo de ') for a in photos.evaluate_all('(imgs)=>imgs.map(img=>img.alt)'))
        assert 'Lieu fictif' not in page.locator('[data-testid="stMain"]').inner_text()
        page.locator('[data-testid="stMain"]').evaluate('(el)=>el.scrollTop=0')
        page.screenshot(path=str(screenshots/'explorer-desktop.png'),full_page=True,animations='disabled')
        page.locator('[data-testid="stSidebar"] label').filter(has_text='Mon groupe').click()
        page.get_by_role('combobox',name='Vos groupes',exact=True).click()
        page.get_by_role('option',name='Créer un nouveau groupe',exact=True).click()
        expect(page.get_by_role('textbox',name='Nom du groupe',exact=True)).to_have_value('')
        page.get_by_role('textbox',name='Nom du groupe',exact=True).fill('mhzhgrp')
        people = page.get_by_role('combobox',name='Qui vient ?',exact=True)
        people.fill('khalid')
        page.get_by_role('option').filter(has_text='khalid').first.wait_for()
        people.press('Enter')
        people.press('Escape')
        page.screenshot(path=str(screenshots/'groupe-ajout-prenom.png'),full_page=True,animations='disabled')
        expect(page.get_by_test_id('stMultiSelectTagsContainer').get_by_text('khalid',exact=True)).to_have_count(1)
        # Ne pas enregistrer : le test de persistance utilise une base temporaire dans pytest.
        page.locator('[data-testid="stSidebar"] label').filter(has_text='Ma sortie').click()
        page.get_by_role('button',name='Choisir notre rythme →').click()
        page.get_by_role('button',name='Imaginer notre sortie ✦').wait_for()
        page.screenshot(path=str(screenshots/'sortie-preferences.png'),full_page=True,animations='disabled')
        page.locator('label').filter(has_text=re.compile('^4 étapes$')).click()
        page.get_by_role('button',name='Imaginer notre sortie ✦').click()
        page.get_by_text('Votre moment ensemble prend forme.',exact=True).wait_for(timeout=60000)
        page.get_by_role('button',name='↓ Garder le programme').first.wait_for()
        page.locator('[data-testid="stPlotlyChart"]').first.wait_for()
        preview = page.locator('[data-testid="stPlotlyChart"]').first
        preview.locator('.scatterlayer path.point').first.wait_for()
        assert preview.locator('.scatterlayer path.point').count()==4, 'Les quatre étapes doivent être dessinées'
        assert preview.locator('.scatterlayer .textpoint').all_text_contents()==['1','2','3','4']
        page.screenshot(path=str(screenshots/'sortie-resultat.png'),full_page=True,animations='disabled')
        top = preview.bounding_box()['y']
        page.locator('[data-testid="stMain"]').evaluate('(el,y)=>el.scrollTop+=y-160',top)
        page.screenshot(path=str(screenshots/'sortie-detail.png'),animations='disabled')
        boxes = page.locator('[data-testid="stPlotlyChart"]').evaluate_all('(nodes) => nodes.map(n => ({width:n.getBoundingClientRect().width, height:n.getBoundingClientRect().height}))')
        assert any(b['width']>100 and b['height']>200 for b in boxes), 'Graphique de parcours sans dimensions visibles'
        assert page.locator('[data-testid="stException"]').count()==0
        with page.expect_download() as download_info:
            page.get_by_role('button',name='↓ Garder le programme').first.click()
        with TemporaryDirectory(prefix='citymind-download-') as directory:
            path=Path(directory)/'programme.txt'
            download_info.value.save_as(path)
            programme=path.read_text(encoding='utf-8')
            assert 'CITYMIND' in programme and '4. ' in programme
            assert 'avis initiaux' in programme and 'simulés' in programme and 'Distances non routières' in programme
            assert 'Lieu fictif' not in programme
        phone = browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
        phone.goto('http://127.0.0.1:8501')
        phone.get_by_role('button',name='Explorer la démonstration',exact=True).click()
        phone.get_by_role('button',name='Composer ma sortie →',exact=True).wait_for(timeout=60000)
        phone.screenshot(path=str(screenshots/'accueil-mobile.png'),full_page=True,animations='disabled')
        assert phone.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Débordement horizontal mobile'
        assert phone.locator('[data-testid="stMain"]').evaluate('(el) => el.scrollWidth <= el.clientWidth'), 'Débordement du contenu mobile'
        phone.get_by_role('button',name='Composer ma sortie →',exact=True).click()
        phone.get_by_role('button',name='Choisir notre rythme →').click()
        phone.get_by_role('button',name='Imaginer notre sortie ✦').click()
        phone.get_by_text('Votre moment ensemble prend forme.',exact=True).wait_for(timeout=60000)
        phone_preview = phone.locator('[data-testid="stPlotlyChart"]').first
        phone_preview.locator('.scatterlayer path.point').first.wait_for()
        assert phone_preview.locator('.scatterlayer path.point').count()==3
        phone.locator('[data-testid="stMain"]').evaluate('(el,y)=>el.scrollTop+=y-100',phone_preview.bounding_box()['y'])
        phone.screenshot(path=str(screenshots/'sortie-mobile.png'),animations='disabled')
        assert phone.locator('[data-testid="stMain"]').evaluate('(el) => el.scrollWidth <= el.clientWidth'), 'Débordement du parcours mobile'
        assert phone.locator('[data-testid="stException"]').count()==0
        browser.close()
    print('Chrome : accueil, catalogue, parcours ordinateur/mobile, étapes dessinées et téléchargement vérifiés.')
    print(f'Captures : {screenshots}')


if __name__=='__main__':
    main()
