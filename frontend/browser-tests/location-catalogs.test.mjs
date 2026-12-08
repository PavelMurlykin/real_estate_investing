import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  createAuthenticatedPage, fixtureManifest, getCsrfToken, isolatedBaseUrl, isolatedWritesEnabled,
} from './isolated-helpers.mjs'

test('manages canonical dictionaries while preserving locality identities and project links', {
  skip: isolatedWritesEnabled ? false : 'requires isolated stack', timeout: 180000,
}, async (context) => {
  const { page, trackCleanup } = await createAuthenticatedPage(context, 'moderator', { width: 1440, height: 1100 })
  const request = page.context().request
  const url = (path) => new URL(path, isolatedBaseUrl).href
  const headers = { 'X-CSRFToken': await getCsrfToken(page.context()) }
  const read = async (path) => {
    const response = await request.get(url(path))
    assert.equal(response.status(), 200, await response.text())
    return response.json()
  }
  const snapshots = []
  const projectTemplate = await read(`/api/v1/complexes/${fixtureManifest.complexId}/`)
  for (const id of [fixtureManifest.pushkinLocationId, fixtureManifest.strelnaLocationId]) {
    const sourceLocation = await read(`/api/v1/location-catalogs/localities/${id}/`)
    const localityResponse = await request.post(url('/api/v1/location-catalogs/localities/'), {
      headers,
      data: { name: `E2E территория ${Date.now()}-${id}`,
        typeId: sourceLocation.typeId, parentId: sourceLocation.parentId },
    })
    assert.equal(localityResponse.status(), 201, await localityResponse.text())
    const location = await localityResponse.json()
    trackCleanup(`/api/v1/location-catalogs/localities/${location.id}/`)
    const created = await request.post(url('/api/v1/complexes/'), { headers, data: {
      name: `E2E справочник ${location.name} ${Date.now()}`, locationId: location.id,
      developerId: projectTemplate.developerId, realEstateClassId: projectTemplate.realEstateClassId,
      realEstateTypeId: projectTemplate.realEstateTypeId, buildings: [{ number: '1' }],
    } })
    assert.equal(created.status(), 201, await created.text())
    const project = await created.json()
    trackCleanup(`/api/v1/complexes/${project.id}/`)
    const bindings = await read(`/api/v1/complexes/${project.id}/locations/`)
    snapshots.push({ location, project, bindings, sourceLocation })
  }
  const [first, second] = snapshots
  await page.goto(url('/locations/localities?q=' + encodeURIComponent(first.location.name)))
  await page.getByRole('table', { name: 'Населённые пункты', exact: true }).getByText('Пушкинский район', { exact: true }).waitFor()
  assert.equal(await page.getByRole('button', { name: 'Обновить данные' }).count(), 0)
  await page.getByRole('link', { name: `Изменить: ${first.location.name}`, exact: true }).click()
  const editor = page.getByRole('complementary', { name: 'Редактирование записи' })
  await editor.getByLabel('Название *', { exact: true }).fill(`${first.location.name} обновлено`)
  const renamed = page.waitForResponse((response) => response.request().method() === 'PATCH' && new URL(response.url()).pathname === `/api/v1/location-catalogs/localities/${first.location.id}/`)
  await editor.getByRole('button', { name: 'Сохранить', exact: true }).click()
  assert.equal((await renamed).status(), 200)
  const detail = await read(`/api/v1/location-catalogs/localities/${first.location.id}/`)
  assert.equal(detail.name, `${first.location.name} обновлено`)
  assert.deepEqual(detail.identifiers, first.location.identifiers)
  assert.deepEqual((await read(`/api/v1/complexes/${first.project.id}/locations/`)).locations.map(({ id }) => id), first.bindings.locations.map(({ id }) => id))

  await page.goto(url('/locations/?model=locality&q=' + encodeURIComponent(second.location.name)))
  await page.getByRole('link', { name: `Изменить: ${second.location.name}`, exact: true }).click()
  await editor.getByLabel('Название *', { exact: true }).fill(`${second.location.name} обновлено`)
  const secondSaved = page.waitForResponse((response) => response.request().method() === 'PATCH'
    && new URL(response.url()).pathname === `/api/v1/location-catalogs/localities/${second.location.id}/`)
  await editor.getByRole('button', { name: 'Сохранить', exact: true }).click()
  assert.equal((await secondSaved).status(), 200)
  const secondDetail = await read(`/api/v1/location-catalogs/localities/${second.location.id}/`)
  assert.equal(secondDetail.name, `${second.location.name} обновлено`)
  assert.deepEqual(secondDetail.identifiers, second.location.identifiers)
  assert.deepEqual((await read(`/api/v1/complexes/${second.project.id}/locations/`)).locations.map(({ id }) => id), second.bindings.locations.map(({ id }) => id))
  assert.equal((await request.delete(url(`/api/v1/location-catalogs/localities/${second.location.id}/`), { headers })).status(), 409)

  const createdRows = []
  for (const [key, name, type] of [
    ['regions', `E2E субъект ${Date.now()}`, 'Регион'],
    ['districts', `E2E район ${Date.now()}`, 'Административный район'],
    ['localities', `E2E посёлок ${Date.now()}`, 'Поселок'],
  ]) {
    await page.goto(url(`/locations/${key}`))
    const form = page.getByRole('complementary', { name: 'Добавление записи' })
    await form.getByLabel('Название *', { exact: true }).fill(name)
    await form.getByRole('combobox', { name: 'Тип *', exact: true }).fill(type)
    await form.getByRole('option', { name: type, exact: true }).first().click()
    if (createdRows.length) {
      const parent = createdRows.at(-1)
      await form.getByRole('combobox', { name: 'Родительская территория *', exact: true }).fill(parent.name)
      await form.getByRole('option', { name: new RegExp(parent.name) }).click()
    }
    const pending = page.waitForResponse((response) => response.request().method() === 'POST' && new URL(response.url()).pathname === `/api/v1/location-catalogs/${key}/`)
    await form.getByRole('button', { name: 'Сохранить', exact: true }).click()
    const response = await pending
    assert.equal(response.status(), 201, await response.text())
    const row = await response.json()
    trackCleanup(`/api/v1/location-catalogs/${key}/${row.id}/`)
    createdRows.push(row)
    assert.equal(row.parentId, createdRows.length > 1 ? createdRows.at(-2).id : null)
  }
  const village = createdRows.at(-1)
  const hidden = await request.patch(url(`/api/v1/location-catalogs/localities/${village.id}/`), {
    headers, data: { isActive: false },
  })
  assert.equal(hidden.status(), 200, await hidden.text())
  await page.goto(url('/locations/localities?status=inactive&q=' + encodeURIComponent(village.name)))
  await page.getByText('Записей не найдено').waitFor()
  const visible = await request.patch(url(`/api/v1/location-catalogs/localities/${village.id}/`), {
    headers, data: { isActive: true },
  })
  assert.equal(visible.status(), 200, await visible.text())
  await page.goto(url('/locations/localities?q=' + encodeURIComponent(village.name)))
  await page.getByRole('button', { name: `Удалить: ${village.name}`, exact: true }).click()
  const removed = page.waitForResponse((response) => response.request().method() === 'DELETE' && new URL(response.url()).pathname === `/api/v1/location-catalogs/localities/${village.id}/`)
  await page.getByRole('alertdialog').getByRole('button', { name: 'Удалить', exact: true }).click()
  assert.equal((await removed).status(), 204)
  for (const width of [1440, 1280, 360]) {
    await page.setViewportSize({ width, height: 1000 })
    for (const key of ['regions', 'localities', 'districts']) {
      await page.goto(url(`/locations/${key}`))
      await page.getByRole('table').waitFor()
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth))
      const table = page.getByRole('table')
      assert.equal(await table.getByRole('columnheader', { name: 'Статус' }).count(), 0)
      assert.ok(await table.evaluate(({ parentElement }) => parentElement.scrollWidth <= parentElement.clientWidth))
      assert.equal(await table.locator('.row-actions .row-action').first().isVisible(), true)
    }
  }
  const { page: other } = await createAuthenticatedPage(context, 'other', { width: 1280, height: 900 })
  await other.goto(url('/locations/localities?q=' + encodeURIComponent(`${first.location.name} обновлено`)))
  await other.getByRole('table').waitFor()
  assert.equal(await other.getByRole('button', { name: 'Сохранить', exact: true }).count(), 0)
  assert.equal((await other.request.patch(url(`/api/v1/location-catalogs/localities/${first.location.id}/`), {
    headers: { 'X-CSRFToken': await getCsrfToken(other.context()) }, data: { name: 'Запрещено' },
  })).status(), 403)
  for (const { sourceLocation } of snapshots) {
    const source = await read(`/api/v1/location-catalogs/localities/${sourceLocation.id}/`)
    assert.equal(source.name, sourceLocation.name)
    assert.deepEqual(source.identifiers, sourceLocation.identifiers)
  }
})
