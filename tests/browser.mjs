// Run on a disposable local database seeded with the demo management command.
import { chromium } from 'playwright';
import assert from 'node:assert/strict';

const base = process.env.TEST_URL || 'http://127.0.0.1:8091';
assert.ok(/^http:\/\/127\.0\.0\.1:\d+$/.test(base));
const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
const p = await browser.newPage();
p.setDefaultTimeout(8000);
const errors = [];
p.on('pageerror', error => errors.push(error.message));
p.on('response', r => { if (r.url().startsWith(base) && r.status() >= 400) errors.push(r.url()); });
const open = name => p.goto(base+'/pages/'+name+'.html');
const pass = 'LocalDemo42!';
const phone = '8'+Date.now().toString().slice(-9);
async function signOut() {
    await p.evaluate(()=>localStorage.clear());
}
async function login(role, number) {
    await open(role+'-login');
    await p.fill('#phone',number);
    await p.fill('#password',pass);
    await p.click('#loginForm button');
    await p.waitForURL('**/dashboard.html');
}
async function register(partner, number) {
    await open(partner ? 'partner-register' : 'register');
    const fields = {firstName:'QA',lastName:'Tester',email:'tester@example.org',phone:number,password:pass};
    if (partner) Object.assign(fields,{experience:'2',locality:'Sector 2'});
    else fields.confirmPassword=pass;
    for(const [field,value] of Object.entries(fields)) await p.fill('#'+field,value);
    await p.click('#registerForm button');
    await p.waitForURL('**/'+(partner?'partner-':'')+'login.html');
}
async function checkWidth() {
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),p.url());
}
try {
    await p.setViewportSize({width:360,height:800});
    await register(true,phone);
    await login('partner',phone);
    await p.click('text=Submit simulated KYC');
    await p.waitForSelector('text=Waiting for admin verification');
    await checkWidth();
    await signOut();
    await login('admin','9000000003');
    const partner = p.locator('article').filter({hasText:'QA Tester'}).last();
    await partner.getByText('Verify demo KYC').click();
    await partner.getByText('Approve',{exact:true}).click();
    await partner.getByText(/Approval APPROVED/).waitFor();
    await checkWidth();
    await signOut();
    const customer = '7'+phone.slice(1);
    await register(false,customer);
    await p.fill('#passPhone',customer);
    await p.fill('#passPassword',pass);
    await p.click('#passwordForm button');
    await p.waitForURL('**/my-bookings.html');
    await open('profile');
    await p.waitForSelector('text=QA Tester');
    await p.fill('#firstName','Updated');
    await p.click('#editForm button');
    await p.waitForSelector('#editSuccess');
    await p.reload();
    await p.waitForSelector('text=Updated Tester');
    for (const file of ['my-bookings','services','location','notifications','profile']) {
        await open(file);
        await p.waitForLoadState('networkidle');
        await checkWidth();
    }
    assert.deepEqual(errors,[]);
    console.log('Onboarding, KYC, approval, registration, profile and mobile layout passed');
} finally {
    await browser.close();
}
