const {chromium}=require("playwright");
(async()=>{
const browser=await chromium.launch({channel:"msedge",headless:true})
try{
const page=await browser.newPage()
page.setDefaultTimeout(12000)
async function downloads(){
 for(const name of ['CSV','XLSX']){
 const [file]=await Promise.all([page.waitForEvent('download'),page.getByRole('button',{name,exact:true}).click()])
 if(await file.failure())throw Error('Download failed')
 console.log(file.suggestedFilename())
 }
}
await page.goto("http://127.0.0.1:8515")
await page.locator('[name=email]').fill("seller@example.com")
await page.locator('[name=password]').fill(process.env.DEMO_PASSWORD)
await page.getByRole("button",{name:/Sign in/}).click()
await page.getByText('Go to reports').click()
for(const [ext,status,width] of [["csv","Imported",1366],["xlsx","Duplicate",390]]){
await page.setViewportSize({width,height:820})
await page.locator("input[type=file]").setInputFiles("../sample-data/Demo."+ext)
await page.getByRole("button",{name:"Import report"}).click()
await page.getByText(status,{exact:true}).waitFor()
if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth)) throw Error("Overflow")
console.log(width,ext,status)
}
await page.reload()
await page.getByText('Reports',{exact:true}).click()
await page.getByText("Duplicate",{exact:true}).waitFor()
console.log("History persisted")
await page.getByText("Dashboard",{exact:true}).click()
for(const width of [390,1366]){
 await page.setViewportSize({width,height:820})
 await page.getByText('36.07%',{exact:true}).waitFor()
 await page.getByRole('button',{name:/ROAS/}).click()
 await page.getByText('ROAS by report period').waitFor()
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Dashboard overflow')
 console.log(width,'Dashboard verified')
}
await page.locator('[name=end]').fill('2026-01-06')
await page.getByText('Apply',{exact:true}).click()
await page.getByText(/No complete periods/).waitFor()
await page.getByText('All dates',{exact:true}).click()
await page.getByText('36.07%',{exact:true}).waitFor()
console.log('Filters passed')
const theme=page.getByRole('button',{name:'Dark mode'})
await theme.click()
await page.getByText('Light mode').waitFor()
await theme.click()
await page.getByText('Dark mode').waitFor()
await downloads()
await page.getByRole('button',{name:'Search terms',exact:true}).click()
await page.getByText('5 results').waitFor()
await page.getByRole('searchbox').fill('BLUE')
await page.getByText('1 result').waitFor()
await page.getByText('Reset filters').click()
await page.getByText('5 results').waitFor()
await page.getByRole('button',{name:/Spend ↓/}).click()
await page.locator('tbody tr').first().getByText('steel mug').waitFor()
await page.locator('select').filter({hasText:'No orders'}).selectOption('zero')
await page.getByText('3 results').waitFor()
await downloads()
for(const width of [1366,390]){
 await page.setViewportSize({width,height:820})
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Terms overflow')
 console.log(width,'Terms passed')
}
await page.getByRole("button",{name:"Recommendations"}).click()
await page.getByText("coffee tumbler",{exact:true}).waitFor()
await page.getByLabel("Minimum clicks").fill("25")
await page.getByText("Apply rules").click()
await page.getByText("coffee tumbler",{exact:true}).waitFor({state:"hidden"})
await page.getByText("ceramic mug",{exact:true}).waitFor()
await page.getByText("Reset rules").click()
await downloads()
await page.getByText("coffee tumbler",{exact:true}).waitFor()
for(const width of [390,1366]){
 await page.setViewportSize({width,height:820})
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error("Recommendations overflow")
 console.log(width,"Recommendations passed")
}
await page.getByText('Sign out',{exact:true}).click()
await page.locator('[name=email]').fill('admin@example.com')
await page.locator('[name=password]').fill(process.env.DEMO_PASSWORD)
await page.getByRole('button',{name:/Sign in/}).click()
await page.getByText('Admin dashboard').waitFor()
await page.getByText('+ Add account').click()
await page.getByText('Cancel').click()
await page.getByText('Suspend',{exact:true}).click()
await page.getByText('Activate',{exact:true}).click()
await page.getByText('Suspend',{exact:true}).waitFor()
await page.getByText('Reset password',{exact:true}).first().click()
await page.getByText('Cancel').click()
for(const [name,value] of [['Uploads','Imported · 5 rows'],['Errors','Duplicate · 0 rows'],['Activity','Signed in'],['Settings','Workspace branding']]){
 await page.getByRole('button',{name,exact:true}).click()
 await page.getByText(value,{exact:true}).first().waitFor()
}
await page.getByLabel('App name').fill('Test workspace')
await page.getByLabel('Minimum clicks').fill('25')
await page.getByText('Save settings').click()
await page.getByText('Test workspace',{exact:true}).waitFor()
await page.reload()
await page.getByText('Test workspace',{exact:true}).waitFor()
for(const width of [390,1366]){
 await page.setViewportSize({width,height:820})
 if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error("Admin overflow")
 console.log(width,"Admin passed")
}
}finally{await browser.close()}
})()




