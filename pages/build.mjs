import { marked } from 'marked';
import { readFileSync, writeFileSync, mkdirSync, copyFileSync, statSync } from 'node:fs';
import { resolve, relative } from 'node:path';
import { createHash } from 'node:crypto';

const output = process.argv[2];
mkdirSync(output);
mkdirSync(output + '/lab');
const repo = 'https://github.com/snowch-labs/course-and-lab-shared';
const policyLinks = new Set([
  'mailto:chsnow123@gmail.com',
  repo + '/issues/new',
  'https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html#section4',
  'https://www.gnu.org/licenses/gpl-3.0.en.html#section8',
  'https://docs.kernel.org/process/kernel-enforcement-statement.html',
]);
const guides = new Map([
  ['creating-a-lab', 'Create a lab'],
  ['migrating-a-lab', 'Migrate a lab'],
  ['runtime-profiles', 'Choose a runtime'],
  ['course-design-guide', 'Teaching standards'],
  ['learning-review', 'Review a lesson'],
  ['lab-acceptance', 'Check readiness'],
  ['site-licensing', 'Licences and source access'],
  ['licence-compliance-and-remediation', 'Report a concern or missing source'],
  ['licensing-checklist', 'Review licences'],
]);
function page(file, title, body) {
  writeFileSync(output + '/' + file + '.html', `<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; base-uri 'none'; form-action 'none'">
<title>${title} · Snowch Labs</title>
<link rel="stylesheet" href="./style.css">
<a class="skip" href="#main">Skip to content</a>
<header><a class="brand" href="./">Snowch Labs</a>
<nav aria-label="Main"><a href="./#guides">Guides</a><a href="./lab/">UTF-8 lab</a><a href="./linux/">Linux demo</a><a href="${repo}">GitHub</a></nav></header>
<main id="main">${body}</main>
<footer><a href="./">Snowch Labs</a><a href="./licence.txt">MIT licence</a><a href="${repo}/tree/main/pages">Site source</a></footer>
</html>\n`);
}

const links = [...guides].map(([name, label]) =>
  `<li><a href="./${name}.html">${label}</a></li>`);
page('index', 'Course and lab guides', `
<section class="hero">
<div><small>Course &amp; lab guides</small>
<h1>Build a lab that<br>teaches one idea.</h1>
<p>Count bytes with browser JavaScript, or run C in x86-64 Linux on WebAssembly. Linux downloads 40 to 60 MB the first time you start it.</p>
<a class="button" href="./lab/">Try the UTF-8 lab <span aria-hidden="true">→</span></a>
<a class="linux-link" href="./linux/">Try Linux →</a></div>
<figure aria-label="Example UTF-8 encoding. A is one byte, represented by 01000001 in binary.">
<figcaption>UTF-8 <span>01 BYTE</span></figcaption>
<strong>A</strong><div class="bits" aria-hidden="true">${[...'01000001'].map(bit => `<b class="bit${bit}">${bit}</b>`).join('')}</div>
</figure></section>
<section id="guides"><h2>Guides for lab authors</h2>
<div class="groups">${['Get started', 'Design the lesson', 'Before you share'].map((label, i) =>
  `<section><small>0${i+1} / ${label}</small><ul>${links.slice([0,3,5][i], [3,5,links.length][i]).join('')}</ul></section>`).join('')}</div></section>
<section><h2>Linux in your browser</h2>
<p><a href="./linux/">Open Bash and GCC</a> to edit, compile and run a C program in your browser.</p>
<a href="./licence-compliance-and-remediation.html#report-a-concern">Report missing source for an earlier release</a></section>`);

for (const [name, title] of guides) {
  const source = readFileSync('docs/' + name + '.md', 'utf8');
  const sections = [];
  const html = marked.parse(source, {
    walkTokens(token) {
      if (token.type === 'html' && !['<a id="cuda-python-example">', '</a>'].includes(token.raw.trim()))
        throw Error('Unexpected HTML ' + token.raw);
      if (token.type === 'image') throw Error('Review images before including them');
      if (token.type !== 'link' || token.href === 'http://127.0.0.1:8000/') return;
      if (name === 'licence-compliance-and-remediation' && policyLinks.has(token.href)) return;
      const live = 'https://snowch-labs.github.io/course-and-lab-shared/';
      if (['lab/', 'linux/', 'linux/site/index.html', 'linux/complete-corresponding-source.tar.gz']
          .some(route => token.href === live + route)) {
        token.href = './' + token.href.slice(live.length);
        return;
      }
      if (token.href === '../LICENSE') { token.href = './licence.txt'; return; }
      const [path, anchor] = token.href.split('#');
      const target = relative('.', resolve('docs', path));
      if (target.startsWith('../') || !/^[\w./-]+$/.test(path)) throw Error(path);
      const kind = statSync(target).isDirectory() ? 'tree' : 'blob';
      const local = guides.has(path.replace(/\.md$/, ''));
      token.href = (local ? './' + path.replace(/\.md$/, '.html') : repo + '/' + kind + '/main/' + target)
        + (anchor ? '#' + anchor : '');
    },
    renderer: Object.assign(new marked.Renderer(), {
      table(token) {
        const table = marked.Renderer.prototype.table.call(this, token);
        const labels = token.header.map(cell => this.parser.parseInline(cell.tokens));
        const records = token.rows.map(row => '<dl>' + row.map((cell, i) =>
          '<dt>' + labels[i] + '</dt><dd>' + (this.parser.parseInline(cell.tokens) || '—') + '</dd>'
        ).join('') + '</dl>');
        return table + '<div class="records">' + records.join('') + '</div>';
      },
      heading({ depth, tokens, text }) {
        const id = text.toLowerCase().replace(/[^a-z0-9 ]/g, '').trim().replace(/ +/g, '-');
        const label = this.parser.parseInline(tokens);
        if (depth === 2) sections.push(`<li><a href="#${id}">${label}</a></li>`);
        return `<h${depth} id="${id}">${label}</h${depth}>`;
      }
    })
  });
  page(name, title, `<div class="guide"><aside><a href="./#guides">← All guides</a>
    ${sections.length > 2 ? `<details><summary>On this page</summary><ul>${sections.join('')}</ul></details>` : ''}
    </aside><article>${html}<a href="./#guides">Back to guides ↑</a></article></div>`);
}
copyFileSync('LICENSE', output + '/licence.txt');
copyFileSync('pages/style.css', output + '/style.css');
for (const name of ['index.html', 'style.css', 'app.mjs', 'LICENSE'])
  copyFileSync('templates/minimal-lab/site/' + name, output + '/lab/' + name);

mkdirSync(output + '/linux');
// The demo is a consumer of a pinned runtime release. Its pin is served at
// the site root, and the shell files it uses are copied unchanged.
copyFileSync('runtime.json', output + '/runtime.json');
const files = ['gpu-check.css', 'gpu-check.mjs', 'linux.css', 'linux.mjs', 'status.mjs', 'theme.js'].map(name => [name, 'pages/linux/' + name]);
for (const name of ['app-status.css', 'backends.mjs', 'code-runner-host.mjs', 'code-runner-settings.mjs', 'code-runner.css',
  'code-runner.mjs', 'editor.css', 'editor.mjs', 'header-controls.LICENSE.txt', 'header-controls.mjs', 'runtime-frame.mjs',
  'runtime-offline.mjs', 'runtime-recovery.css', 'runtime-recovery.mjs', 'settings-choice.mjs', 'terminal.css', 'terminal.mjs'])
  files.push(['shell/' + name, 'platform/shell/src/' + name]);
// Browsers keep these files for 10 minutes. Their folder is named after their
// content, so a page never runs with the files of another deploy.
const digest = data => createHash('sha256').update(data).digest('hex').slice(0, 12);
const version = digest(files.map(([name, from]) => name + ' ' + digest(readFileSync(from)) + '\n').join(''));
mkdirSync(output + '/linux/' + version + '/shell', {recursive: true});
for (const [name, from] of files) copyFileSync(from, output + '/linux/' + version + '/' + name);
for (const name of ['index.html', 'gpu-check.html']) writeFileSync(output + '/linux/' + name, readFileSync('pages/linux/' + name, 'utf8')
  .replace(/(href|src)="\.\/([\w./-]+\.(?:css|m?js|txt))"/g, (all, attribute, name) => {
    if (!files.some(([file]) => file === name)) throw Error('Not a file of the demo: ' + name);
    return `${attribute}="./${version}/${name}"`;
  })
  .replace('href="../style.css"', `href="../style.css?v=${digest(readFileSync('pages/style.css'))}"`));
