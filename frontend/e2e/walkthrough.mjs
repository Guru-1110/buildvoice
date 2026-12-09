import assert from 'node:assert/strict'
import {mkdir} from 'node:fs/promises'
import {resolve} from 'node:path'
import {chromium} from '@playwright/test'

const baseURL=process.env.BUILDVOICE_URL||'http://127.0.0.1:4173'
const destination=resolve(process.env.WALKTHROUGH_DIR||'../docs')
await mkdir(destination,{recursive:true})
const browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL||'chrome',headless:true})
try {
  const page=await browser.newPage({viewport:{width:1360,height:980},deviceScaleFactor:1})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  await page.goto(baseURL)
  await page.getByRole('option',{name:'Kumar Builders'}).waitFor({state:'attached',timeout:100000})
  await page.screenshot({path:resolve(destination,'order-desk.png'),fullPage:true})
  await page.getByLabel('Order details').fill('3 bags cement')
  await page.getByRole('button',{name:'Review order',exact:true}).click()
  await page.getByRole('button',{name:'PPC cement',exact:true}).click()
  await page.getByRole('button',{name:'Review order',exact:true}).click()
  await page.getByRole('button',{name:'Confirm order',exact:true}).waitFor()
  await page.getByRole('button',{name:'Stock panel',exact:true}).click()
  await page.getByLabel('Search materials').fill('PPC')
  const row=page.getByRole('row').filter({hasText:'CEM-PPC'})
  const before=parseFloat(await row.getByRole('cell').last().innerText())
  await page.getByRole('button',{name:'Noise lab'}).click()
  await page.getByRole('heading',{name:'Speech benchmark'}).waitFor()
  await page.setViewportSize({width:390,height:844})
  await page.getByRole('button',{name:'Order desk',exact:true}).click()
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
  await page.getByLabel('Order details').fill('ஒரு மூட்டை பிபிசி சிமெண்ட்')
  await page.getByRole('button',{name:'Review order',exact:true}).click()
  await page.getByRole('button',{name:'Confirm order',exact:true}).waitFor()
  await page.screenshot({path:resolve(destination,'mobile-review.png'),fullPage:true})
  await page.getByRole('button',{name:'Confirm order',exact:true}).click()
  await page.getByRole('heading',{name:'Order confirmed'}).waitFor()
  await page.getByRole('button',{name:'Stock panel',exact:true}).click()
  await page.getByLabel('Search materials').fill('PPC')
  const after=parseFloat(await page.getByRole('row').filter({hasText:'CEM-PPC'}).getByRole('cell').last().innerText())
  assert.equal(after,before-1)
  assert.deepEqual(errors,[])
  console.log('Verified desktop review, clarification, mobile Tamil confirmation, stock decrement and Noise Lab.')
} finally { await browser.close() }
