import assert from 'node:assert/strict'
import { test } from 'node:test'
import { baseUrl, createPage, screenshot } from './helpers.mjs'

for (const width of [360, 1280]) {
  test(`a failed dictionary can be retried with the keyboard at ${width}px`, async (context) => {
    const page = await createPage(context, { width, height: 900 })
    const locationOptions = '**/api/v1/catalog-options/locations/**'
    const payload = {
      page: 1, nextPage: null, totalCount: 1,
      results: [{ id: 1, label: 'Тестовый город' }], selected: [],
    }
    let recovered = false
    await page.route(locationOptions, (route) => {
      if (new URL(route.request().url()).searchParams.get('category') !== 'locality') return route.fallback()
      return recovered
        ? route.fulfill({ status: 200, json: payload })
        : route.fulfill({ status: 503, json: { detail: 'Тестовая ошибка' } })
    })

    await page.goto(new URL('/property', baseUrl).href)
    const locality = page.getByRole('combobox', { name: 'Населённый пункт', exact: true })
    await locality.focus()
    const retry = page.getByRole('button', { name: 'Повторить загрузку справочника', exact: true })
    await retry.waitFor()
    await page.keyboard.press('Tab')
    assert.equal(await retry.and(page.locator(':focus')).count(), 1)
    await screenshot(page, `dictionary-retry-${width}.png`)
    recovered = true
    await page.keyboard.press('Enter')
    const list = page.getByRole('listbox', { name: 'Варианты: Населённый пункт' })
    await list.getByRole('option', { name: 'Тестовый город', exact: true }).waitFor()
    assert.equal(await locality.and(page.locator(':focus')).count(), 1)
    await page.keyboard.press('ArrowDown')
    await page.keyboard.press('Enter')
    await page.waitForURL((url) => url.searchParams.get('localityId') === '1')
  })

  test(`reference filters combine search and choice, clear independently and reset at ${width}px`, async (context) => {
    const page = await createPage(context, { width, height: 1000 })
    const calls = new Set()
    page.on('request', (request) => {
      const path = new URL(request.url()).pathname
      if (path.startsWith('/api/v1/catalog-options/')) calls.add(path)
    })
    const propertyResponse = await page.request.get(new URL('/api/v1/properties/', baseUrl).href)
    const property = (await propertyResponse.json()).results.find((row) => row.localityId)
    assert.ok(property, 'A property is required to check cascades')
    const dictionaries = ['locations', 'developers', 'complexes', 'buildings', 'layouts']
    const automaticLoads = Promise.all(dictionaries.map((dictionary) => (
      page.waitForResponse((response) => new URL(response.url()).pathname === `/api/v1/catalog-options/${dictionary}/`)
    )))
    await page.goto(new URL('/property?customerId=42', baseUrl).href)
    await page.getByRole('heading', { name: 'Объекты недвижимости', exact: true }).waitFor()
    await page.waitForFunction(() => [...document.querySelectorAll('.searchable-select input')].length === 7)
    for (const response of await automaticLoads) assert.equal(response.status(), 200)
    for (const dictionary of dictionaries) {
      assert.ok(calls.has(`/api/v1/catalog-options/${dictionary}/`), `${dictionary} should load automatically`)
    }
    assert.equal(await page.getByLabel('Поиск по каталогу', { exact: true }).count(), 0)
    assert.equal(await page.getByLabel('Сортировка', { exact: true }).count(), 0)
    assert.equal(await page.getByRole('button', { name: /Загрузить варианты|Показать ещё варианты/ }).count(), 0)
    const locality = page.getByRole('combobox', { name: 'Населённый пункт', exact: true })
    await locality.click()
    const searched = page.waitForResponse((response) => {
      const address = new URL(response.url())
      return address.pathname === '/api/v1/catalog-options/locations/'
        && address.searchParams.get('category') === 'locality'
        && address.searchParams.get('q') === property.city
    })
    await locality.fill(property.city)
    const lookup = await searched
    assert.equal(lookup.status(), 200)
    const choice = (await lookup.json()).results.find((item) => item.id === property.localityId)
    assert.ok(choice)
    await page.getByRole('listbox', { name: 'Варианты: Населённый пункт', exact: true }).getByRole('option', { name: choice.label, exact: true }).click()
    await page.waitForURL((url) => url.searchParams.get('localityId') === String(choice.id))
    const complexes = await (await page.request.get(new URL(`/api/v1/catalog-options/complexes/?localityId=${choice.id}`, baseUrl).href)).json()
    const complex = complexes.results.find((item) => item.label === property.realEstateComplex)
    assert.ok(complex)
    await page.getByRole('combobox', { name: 'Жилой комплекс', exact: true }).click()
    await page.getByRole('listbox', { name: 'Варианты: Жилой комплекс', exact: true }).getByRole('option', { name: complex.label, exact: true }).click()
    await page.waitForURL((url) => url.searchParams.get('realEstateComplex') === String(complex.id))
    await page.getByLabel('Площадь, м²: от', { exact: true }).fill(property.area)
    await locality.click()
    await page.getByRole('listbox', { name: 'Варианты: Населённый пункт', exact: true }).getByRole('option', { name: 'Все', exact: true }).click()
    await page.waitForURL((url) => !url.searchParams.has('localityId'))
    assert.equal(new URL(page.url()).searchParams.has('realEstateComplex'), false)
    assert.equal(new URL(page.url()).searchParams.get('areaFrom'), property.area)
    assert.equal(new URL(page.url()).searchParams.get('customerId'), '42')
    await page.getByLabel('Номер квартиры').fill('zz-no-match-filter-827')
    await page.getByRole('heading', { name: 'По вашему запросу ничего не найдено', exact: true }).waitFor()
    await page.getByRole('button', { name: 'Сбросить', exact: true }).click()
    await page.waitForURL((url) => url.search === '?customerId=42')
    const table = page.getByRole('table', { name: 'Список объектов недвижимости' })
    await table.waitFor()
    assert.equal(await page.getByLabel('Площадь, м²: от', { exact: true }).inputValue(), '')
    assert.equal(await locality.inputValue(), '')
    await table.getByRole('button', { name: 'Стоимость', exact: true }).click()
    await page.waitForURL((url) => url.searchParams.get('ordering') === 'propertyCost')
    await table.getByRole('columnheader', { name: 'Стоимость' }).and(page.locator('[aria-sort="ascending"]')).waitFor()
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true)
    await screenshot(page, `filter-controls-${width}.png`)
  })
}
