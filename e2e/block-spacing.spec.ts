import { readFileSync } from "node:fs"
import { expect, type Page } from "@playwright/test"
// @ts-expect-error plain JavaScript
import { measurePage } from "./measure.js"
import { test } from "./fixtures"

// Spacing between the blocks, measured on the "block_spacing" page of create_demo_pages.
//
// The measures are compared to the ones committed in block-spacing.spec.ts-snapshots/: any
// change of spacing, wanted or not, shows in the diff. The anomalies are written next to the
// measures, so that the known ones don't fail the test but a new one does.
// After a wanted change: npx playwright test block-spacing --update-snapshots
const PAGE = "/menu_page/block_spacing/"
const EXAMPLES = "sites_conformes/core/page_templates/example_pages.json"
const HEROES = [
  "hero-text-image-sans-fond",
  "hero-text-image-avec-fond",
  "hero-text-wide-image-sans-fond",
  "hero-text-wide-image-avec-fond",
  "hero-text-background-image-image",
  "hero-text-background-image-couleur",
  "old-hero-image",
  "old-hero-couleur",
]

const VIEWPORTS = {
  bureau: { width: 1280, height: 900 },
  mobile: { width: 390, height: 844 },
}

type Gap = {
  from: string
  to: string
  fromNumber: number | null
  toNumber: number | null
  size: number
  anomalies: string[]
}
type Block = {
  number: number
  name: string
  padding: { top: number; bottom: number } | null
}

function table(rows: string[][]) {
  const widths = rows[0].map((_, i) => Math.max(...rows.map((r) => r[i].length)))
  return `${rows
    .map((row) =>
      row
        .map((cell, i) => cell.padEnd(widths[i]))
        .join("  ")
        .trimEnd(),
    )
    .join("\n")}\n`
}

const label = (number: number | null, name: string) =>
  number ? `${number}. ${name}` : name

function gapRow(gap: Gap) {
  return [
    label(gap.fromNumber, gap.from),
    label(gap.toNumber, gap.to),
    `${gap.size}`,
    gap.anomalies.join(", "),
  ]
}

const GAP_HEADER = ["Après", "Avant", "Espace (px)", "Anomalies"]

async function open(page: Page, url: string) {
  // The size of the images doesn't matter here: a fixed one gives the same measures everywhere,
  // even on a server that doesn't serve the media files (DEBUG=False)
  await page.route(/\/medias\//, (route) =>
    route.fulfill({
      contentType: "image/svg+xml",
      body: '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="600"/>',
    }),
  )
  const response = await page.goto(url, { waitUntil: "networkidle" })
  expect(response?.status()).toBe(200)
  await page.evaluate(() => document.fonts.ready)
}

const measure = (page: Page): Promise<{ blocks: Block[]; gaps: Gap[] }> =>
  page.evaluate(measurePage)

test.describe("Espacements des blocs", () => {
  for (const [name, viewport] of Object.entries(VIEWPORTS)) {
    test.describe(() => {
      test.use({ viewport })

      test(`Les espaces entre les blocs sont ceux attendus (${name})`, async ({
        page,
      }) => {
        await open(page, PAGE)
        const { blocks, gaps } = await measure(page)
        const paddings = blocks
          .filter(({ padding, name }) => padding && /full|multi|section/.test(name))
          .map(({ number, name, padding }) => [
            label(number, name),
            `${padding!.top}`,
            `${padding!.bottom}`,
          ])
        expect(
          [
            table([GAP_HEADER, ...gaps.map(gapRow)]),
            table([["Marges internes des fonds", "Haut", "Bas"], ...paddings]),
          ].join("\n"),
        ).toMatchSnapshot(`blocs-${name}.txt`)
      })

      test(`Les espaces sous les en-têtes sont ceux attendus (${name})`, async ({
        page,
      }) => {
        const rows = []
        for (const hero of HEROES) {
          await open(page, `${PAGE}block-spacing-${hero}/`)
          // The rest of the page is the same as on the page of the blocks
          rows.push([hero, ...gapRow((await measure(page)).gaps[0]).slice(1)])
        }
        expect(
          table([["En-tête", ...GAP_HEADER.slice(1)], ...rows]),
        ).toMatchSnapshot(`en-tetes-${name}.txt`)
      })

      test(`Les espaces sont ceux attendus sur des pages de sites existants (${name})`, async ({
        page,
      }) => {
        test.slow()
        const tables = []
        for (const slug of Object.keys(JSON.parse(readFileSync(EXAMPLES, "utf8")))) {
          await open(page, `/menu_page/example_pages/${slug}/`)
          const { gaps } = await measure(page)
          tables.push(`# ${slug}\n${table([GAP_HEADER, ...gaps.map(gapRow)])}`)
          const overflow = await page.evaluate(
            () => document.documentElement.scrollWidth - window.innerWidth,
          )
          expect(overflow, `${slug} ne défile pas horizontalement`).toBeLessThanOrEqual(0)
        }
        expect(tables.join("\n")).toMatchSnapshot(`exemples-${name}.txt`)
      })
    })
  }
})
