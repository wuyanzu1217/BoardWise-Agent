"""Optional real screenshots on a machine with Playwright Chromium.
Start app.py offline first. Output stays in ignored demo-build/.
Install: python -m pip install playwright; python -m playwright install chromium
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'demo-build'
OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch()
    page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
    page.goto('http://127.0.0.1:8765/')
    page.locator('#q').fill('A板和B板宽度都能定制吗？')
    page.locator('#send').click()
    page.locator('#turns').get_by_text('宽度不支持非标定制。',exact=False).wait_for()
    page.screenshot(path=str(OUT/'retrieval.png'),full_page=True)
    page.locator('button.new').click()
    page.locator('#q').fill('A板墙宽4.2米要几张？')
    page.locator('#send').click()
    page.locator('#turns').get_by_text('至少需要 5 张',exact=False).wait_for()
    page.screenshot(path=str(OUT/'calculation.png'),full_page=True)
    page.goto('http://127.0.0.1:8765/report')
    page.locator('#run').click()
    page.get_by_text('已更新离线评测。').wait_for()
    page.screenshot(path=str(OUT/'evaluation.png'),full_page=True)
    browser.close()
print('Screenshots:',OUT)

