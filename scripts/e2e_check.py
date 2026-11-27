import asyncio
from playwright.async_api import async_playwright

OUT = 'e2e-artifacts'
BASE = 'http://127.0.0.1:5173'

def by_label(pg, text, tag='input'):
    return pg.locator(f'xpath=//label[normalize-space(text())="{text}"]/following-sibling::{tag}[1]')

async def main():
    errors = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        pg = await b.new_page(viewport={'width': 1440, 'height': 950})
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errors.append(str(e)))

        await pg.goto(BASE + '/', wait_until='networkidle'); await pg.wait_for_timeout(700)
        await pg.screenshot(path=f'{OUT}/01_catalog_guest.png')
        print('карточек в каталоге:', await pg.locator('article.card').count())

        await pg.locator('article.card h3 a').first.click(); await pg.wait_for_timeout(900)
        print('закрытый блок у гостя:', await pg.locator('.locked').count() > 0)
        await pg.screenshot(path=f'{OUT}/02_card_guest.png')

        await pg.goto(BASE + '/login', wait_until='networkidle')
        await pg.fill('#email', 'author@demo.local'); await pg.fill('#pwd', 'demo-pass-2026')
        await pg.click('button.primary'); await pg.wait_for_timeout(1400)
        print('вошли как:', (await pg.locator('.who').inner_text()).strip())

        await pg.goto(BASE + '/new', wait_until='networkidle'); await pg.wait_for_timeout(600)
        await by_label(pg, 'Название практики *').fill('Снижение брака на участке сварки')
        await by_label(pg, 'Отрасль *', 'select').select_option(index=1)
        await by_label(pg, 'Пилотный поток *').fill('Сварочный участок')
        await by_label(pg, 'Основной результат *', 'textarea').fill('Брак снижен за счёт стандартизированной работы и входного контроля.')
        await by_label(pg, 'Показатель').fill('Уровень брака')
        await by_label(pg, 'Единица').fill('%')
        await by_label(pg, 'Было').fill('14')
        await by_label(pg, 'Стало').fill('140')
        await pg.locator('h1').click(); await pg.wait_for_timeout(1000)
        print('живой расчёт (ошибка 14→140):', ' '.join((await pg.locator('.note').first.inner_text()).split()))
        await pg.screenshot(path=f'{OUT}/03_editor_warning.png')

        # исправляем на корректные значения и отправляем на модерацию
        await by_label(pg, 'Стало').fill('8')
        await by_label(pg, 'Что лучше', 'select').select_option('down')
        await pg.locator('h1').click(); await pg.wait_for_timeout(1000)
        print('после исправления 14→8:', ' '.join((await pg.locator('.note').first.inner_text()).split()))
        await pg.locator('xpath=//input[@placeholder="Мероприятие 1"]').fill('Ввели входной контроль заготовок')
        await pg.wait_for_timeout(300)
        await pg.locator('xpath=//input[@placeholder="Мероприятие 2"]').fill('Стандартизировали работу сварщика')
        await pg.wait_for_timeout(300)
        await pg.locator('button.primary', has_text='Отправить на модерацию').click()
        await pg.wait_for_timeout(1500)
        print('после отправки адрес:', pg.url.replace(BASE, ''))
        await pg.screenshot(path=f'{OUT}/04_my_cards.png')

        # администратор
        await pg.goto(BASE + '/login', wait_until='networkidle')
        await pg.fill('#email', 'admin@demo.local'); await pg.fill('#pwd', 'demo-pass-2026')
        await pg.click('button.primary'); await pg.wait_for_timeout(1400)
        await pg.goto(BASE + '/moderation', wait_until='networkidle'); await pg.wait_for_timeout(900)
        print('в очереди модерации:', await pg.locator('article.card').count())
        await pg.screenshot(path=f'{OUT}/05_moderation.png')
        await pg.locator('button.primary', has_text='Опубликовать').first.click()
        await pg.wait_for_timeout(1400)
        await pg.goto(BASE + '/', wait_until='networkidle'); await pg.wait_for_timeout(900)
        print('карточек после публикации:', await pg.locator('article.card').count())
        await pg.screenshot(path=f'{OUT}/06_catalog_admin.png')
        await b.close()
    print('ошибок в консоли:', len(errors))
    for e in errors[:6]: print('  ', e[:200])

asyncio.run(main())
