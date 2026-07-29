import AxeBuilder from '@axe-core/playwright'
import { expect, test } from '@playwright/test'

test('completes the founding baseline and writes the first chronicle entry', async ({ page }) => {
  await page.goto('/')

  await expect(page.getByRole('heading', { name: '掌家' })).toBeVisible()
  await expect(page.getByRole('button', { name: '立下家谱' })).toBeVisible()

  await page.getByRole('button', { name: '立下家谱' }).click()

  await expect(page.getByText('家谱已立，第一笔家计待议')).toBeVisible()
  await expect(page.getByText('现银')).toBeVisible()

  await page.getByRole('link', { name: '修史' }).click()
  await expect(page.getByText('永徽三年，河东沈氏始立家谱。')).toBeVisible()
})

test('navigates all four root actions without horizontal overflow', async ({ page }) => {
  await page.goto('/')

  for (const label of ['掌家', '识人', '追因', '修史']) {
    await page.getByRole('link', { name: label }).click()
    await expect(page.getByRole('heading', { name: label })).toBeVisible()
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= document.documentElement.clientWidth,
      ),
    ).toBe(true)
  }
})

const fixedViewports = [
  { width: 320, height: 568 },
  { width: 390, height: 844 },
  { width: 430, height: 932 },
  { width: 667, height: 375 },
]

for (const viewport of fixedViewports) {
  test(`keeps every root screen inside ${viewport.width}x${viewport.height} without scrolling`, async ({
    page,
  }) => {
    await page.setViewportSize(viewport)
    await page.goto('/')
    await page.getByRole('button', { name: '立下家谱' }).click()

    for (const label of ['掌家', '识人', '追因', '修史']) {
      await page.getByRole('link', { name: label }).click()
      await expect(page.getByRole('heading', { name: label })).toBeVisible()

      const dimensions = await page.evaluate(() => {
        const selectors = ['html', 'body', '#app', '.app-shell', '.app-main', '.screen']

        return selectors.map((selector) => {
          const element = document.querySelector<HTMLElement>(selector)
          if (!element) throw new Error(`Missing fixed-view element: ${selector}`)

          return {
            selector,
            vertical: element.scrollHeight - element.clientHeight,
            horizontal: element.scrollWidth - element.clientWidth,
          }
        })
      })

      expect(dimensions).toEqual(
        dimensions.map(({ selector }) => ({ selector, vertical: 0, horizontal: 0 })),
      )
    }
  })
}

test('has no automatically detectable serious accessibility violations', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: '掌家' })).toBeVisible()

  const results = await new AxeBuilder({ page }).analyze()
  const seriousViolations = results.violations.filter(
    ({ impact }) => impact === 'serious' || impact === 'critical',
  )

  expect(seriousViolations).toEqual([])
})

test('reloads the installed application shell while offline', async ({
  browserName,
  context,
  page,
}) => {
  test.fail(
    browserName === 'webkit',
    'Playwright WebKit 26.5 fails navigation internally after context.setOffline(true)',
  )

  await page.goto('/')
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready
  })
  await page.reload()

  await context.setOffline(true)
  await page.goto('/')

  await expect(page.getByRole('heading', { name: '掌家' })).toBeVisible()
})
