// Drive web/boot.html in Playwright's Chromium (pre-installed), against the
// static server with and without COOP/COEP.
//   node scripts/browser.cjs <url> <out.json>
const { chromium } = require("/opt/node-tools/node_modules/playwright");
const { execSync } = require("node:child_process");
const fs = require("node:fs");

function descendants_rss_mib()
{
    const rows = execSync("ps -eo pid=,ppid=,rss=").toString().trim().split("\n").map(l => l.trim().split(/\s+/).map(Number));
    const kids = new Map();
    for(const [pid, ppid] of rows) { if(!kids.has(ppid)) kids.set(ppid, []); kids.get(ppid).push(pid); }
    const rss = new Map(rows.map(([pid, , r]) => [pid, r]));
    let total = 0, largest = 0;
    const walk = pid => { for(const k of kids.get(pid) || []) { total += rss.get(k); largest = Math.max(largest, rss.get(k)); walk(k); } };
    walk(process.pid);
    return { total_mib: Math.round(total / 1024), largest_process_mib: Math.round(largest / 1024) };
}

(async () => {
    const [url, out] = process.argv.slice(2);
    const browser = await chromium.launch();
    const page = await browser.newPage();
    const console_lines = [];
    page.on("console", m => { if(m.type() === "error" || m.type() === "warning") console_lines.push(m.type() + ": " + m.text().slice(0, 300)); });
    page.on("pageerror", e => console_lines.push("pageerror: " + String(e).slice(0, 300)));
    // every request of the page and its workers, with the response body size
    const requests = [];
    page.context().on("requestfinished", async request => {
        let bytes = null;
        try { bytes = (await request.sizes()).responseBodySize; } catch(e) {}
        requests.push({ url: request.url().replace(/^https?:\/\/[^/]+/, ""), bytes });
    });
    const t0 = Date.now();
    await page.goto(url);
    let peak = { total_mib: 0, largest_process_mib: 0 }, result;
    while(Date.now() - t0 < 1500000)
    {
        result = await page.evaluate(() => window.result);
        const m = descendants_rss_mib();
        if(m.total_mib > peak.total_mib) peak = m;
        if(result && result.done) break;
        await new Promise(r => setTimeout(r, 1000));
    }
    result.browser_version = browser.version();
    result.rss_peak = peak;
    result.rss_end = descendants_rss_mib();
    result.console = console_lines.slice(0, 40);
    result.requests = requests;
    fs.writeFileSync(out, JSON.stringify(result, null, 2));
    const brief = { ...result, commands: (result.commands || []).map(c => [c.command, c.ms, c.rc]) };
    console.log(JSON.stringify(brief, null, 1));
    await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
