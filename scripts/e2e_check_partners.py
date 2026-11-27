import asyncio, pathlib
from playwright.async_api import async_playwright

OUT = pathlib.Path('e2e-artifacts-partners'); OUT.mkdir(exist_ok=True)
BASE = 'http://127.0.0.1:5173'

def by_label(pg, text, tag='input'):
    return pg.locator(f'xpath=//label[starts-with(normalize-space(text()),"{text}")]/following-sibling::{tag}[1]')

async def login(pg, email):
    await pg.goto(BASE + '/login', wait_until='networkidle')
    await pg.fill('#email', email); await pg.fill('#pwd', 'demo-pass-2026')
    await pg.click('button.primary'); await pg.wait_for_timeout(1300)

async def main():
    errors = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        ctx = await b.new_context(viewport={'width': 1440, 'height': 950}, accept_downloads=True)
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)

        # 1. гость подаёт заявку партнёра
        await pg.goto(BASE + '/register', wait_until='networkidle')
        await by_label(pg, 'Организация').fill('ООО «Тестовый завод»')
        await by_label(pg, 'ИНН').fill('6658123456')
        await by_label(pg, 'ФИО').fill('Петров Пётр Петрович')
        await by_label(pg, 'Рабочая почта').fill('zavod@example.com')
        await by_label(pg, 'Пароль').fill('Zavod-pass-2026')
        await pg.click('button.primary'); await pg.wait_for_timeout(1500)
        print('заявка отправлена:', 'Заявка отправлена' in await pg.inner_text('h1'))
        await pg.screenshot(path=str(OUT / '1_Заявка_партнёра.png'))

        # 2. админ видит и подтверждает
        await login(pg, 'admin@demo.local')
        await pg.goto(BASE + '/partners', wait_until='networkidle'); await pg.wait_for_timeout(900)
        print('заявок в очереди:', await pg.locator('article.card').count())
        await pg.screenshot(path=str(OUT / '2_Очередь_заявок.png'))
        await pg.locator('button.primary', has_text='Подтвердить').first.click()
        await pg.wait_for_timeout(1300)
        print('после подтверждения осталось:', await pg.locator('article.card').count())

        # 3. справочники
        await pg.goto(BASE + '/dictionaries', wait_until='networkidle'); await pg.wait_for_timeout(800)
        before = await pg.locator('section >> nth=0 >> .card').count()
        await pg.locator('input[placeholder*="отрасли"]').fill('Приборостроение')
        await pg.locator('button.primary', has_text='Добавить').first.click()
        await pg.wait_for_timeout(1200)
        after = await pg.locator('section >> nth=0 >> .card').count()
        print(f'отраслей было {before}, стало {after}')
        await pg.screenshot(path=str(OUT / '3_Справочники.png'))

        # 4. новый партнёр входит и видит закрытую часть + скачивает слайд
        await pg.goto(BASE + '/login', wait_until='networkidle')
        await pg.fill('#email', 'zavod@example.com'); await pg.fill('#pwd', 'Zavod-pass-2026')
        await pg.click('button.primary'); await pg.wait_for_timeout(1400)
        await pg.goto(BASE + '/', wait_until='networkidle'); await pg.wait_for_timeout(700)
        await pg.locator('article.card h3 a').first.click(); await pg.wait_for_timeout(1000)
        locked = await pg.locator('.locked').count()
        print('закрытая часть у подтверждённого партнёра скрыта:', locked > 0)
        async with pg.expect_download() as dl:
            await pg.locator('button', has_text='Выгрузить слайд').click()
        d = await dl.value
        path = await d.path()
        size = pathlib.Path(path).stat().st_size if path else 0
        print('слайд скачан:', d.suggested_filename, size, 'байт')
        await pg.screenshot(path=str(OUT / '4_Карточка_партнёру.png'))
        await b.close()
    print('ошибок в консоли:', len(errors))
    for e in errors[:5]: print('  ', e[:180])

asyncio.run(main())
