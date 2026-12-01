// 建 npm granular token：Read and write / Bypass 2FA / 7 days / All packages
// token 只写临时文件，不打印明文
const { writeFile } = await import("node:fs/promises");
const { join } = await import("node:path");
const OUT = join(process.env.TEMP || ".", "xjj-publish.token");

const t = await taskSpace("jianxian npm check");
const page = t.page("p1") ?? (await t.newPage("p1"));
await page.goto("https://www.npmjs.com/settings/cococo1ng/tokens/granular-access-tokens/new", { timeout: 90000 });
await page.waitForTimeout(2500);

const step1 = await page.evaluate(() => {
  const out = {};
  const rw = document.querySelector("#create-gat_packagesAndScopesPermission_Read-and-write");
  if (rw) { rw.click(); out.perm = rw.checked; }

  const byp = document.querySelector("#create-gat_bypass2FA");
  if (byp && !byp.checked) { byp.click(); out.bypass = byp.checked; }

  const all = document.querySelector("#packagesAll");
  if (all) { all.click(); out.packagesAll = all.checked; }
  return out;
});
await page.fill('input[name="tokenName"]', "xjj-publish-43211");
console.log("step1:", JSON.stringify(step1));

// 过期：点开 combobox 选 7 days
const exp = await page.evaluate(() => {
  const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
  const combo = [...document.querySelectorAll('[role="combobox"]')].find((el) => /30 days/.test(norm(el.innerText)));
  if (!combo) return { ok: false };
  combo.click();
  return { ok: true };
});
await page.waitForTimeout(700);
const exp2 = await page.evaluate(() => {
  const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
  const li = [...document.querySelectorAll('li, [role="option"]')].find((el) => /^7\s*days$/i.test(norm(el.innerText)));
  if (!li) return { ok: false, options: [...document.querySelectorAll("li")].map((l) => norm(l.innerText)).filter(Boolean).slice(0, 12) };
  li.click();
  return { ok: true, text: norm(li.innerText) };
});
console.log("expiry:", JSON.stringify(exp), JSON.stringify(exp2));
await page.waitForTimeout(600);

const before = await page.evaluate(() => {
  const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
  return {
    name: document.querySelector('input[name="tokenName"]')?.value,
    perm: document.querySelector("#create-gat_packagesAndScopesPermission_Read-and-write")?.checked,
    bypass: document.querySelector("#create-gat_bypass2FA")?.checked,
    summary: norm(document.body.innerText).match(/Expires on [^S]{0,40}/)?.[0] || null,
  };
});
console.log("提交前:", JSON.stringify(before));

await page.evaluate(() => {
  const norm = (s) => (s || "").replace(/\s+/g, " ").trim();
  const b = [...document.querySelectorAll("button")].find((x) => /^generate token$/i.test(norm(x.innerText)));
  b?.click();
});

let token = null;
for (let i = 0; i < 30; i++) {
  await page.waitForTimeout(1500);
  const body = await page.evaluate(() => document.body.innerText.replace(/\s+/g, " "));
  const m = body.match(/npm_[A-Za-z0-9]{30,}/);
  if (m) { token = m[0]; break; }
  if (/confirm password/i.test(body)) { console.log("⚠️ 又要求密码确认"); break; }
}
if (!token) {
  const body = await page.evaluate(() => document.body.innerText.replace(/\s+/g, " "));
  console.log("❌ 没抓到 token，页面：", body.slice(0, 800));
  process.exit(3);
}
await writeFile(OUT, token, "utf8");
console.log("✅ token 写入", OUT, "长度", token.length, "前6/后4:", token.slice(0, 6) + "…" + token.slice(-4));
