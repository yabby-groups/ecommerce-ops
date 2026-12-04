import { execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { readFile, mkdir, stat, writeFile } from "node:fs/promises";
import { resolve, sep } from "node:path";
import puppeteer from "puppeteer-core";

const commit = execFileSync("git", ["rev-parse", "HEAD"], { encoding: "utf8" }).trim();
const dirty = Boolean(execFileSync("git", ["status", "--porcelain"], { encoding: "utf8" }).trim());
const version = { edition: "2.0", commit, dirty };
const sources = JSON.parse(await readFile(".runtime/docs/sources.json", "utf8"));
const site = resolve(".runtime/docs/site");
const types = {
  ".css": "text/css", ".mjs": "text/javascript", ".js": "text/javascript",
  ".svg": "image/svg+xml", ".png": "image/png", ".json": "application/json", ".pdf": "application/pdf",
};

const server = createServer(async (request, response) => {
  try {
    const path = resolve(site, "." + decodeURIComponent(new URL(request.url, "http://localhost").pathname));
    if (path !== site && !path.startsWith(site + sep)) throw new Error("outside site");
    const file = (await stat(path)).isDirectory() ? resolve(path, "index.html") : path;
    response.setHeader("Content-Type", (types[file.slice(file.lastIndexOf("."))] || "text/html") + "; charset=utf-8");
    response.end(await readFile(file));
  } catch {
    response.writeHead(404).end();
  }
});

const editions = [
  {
    file: "whitepaper.pdf",
    title: "企业数字员工与数字团队",
    subtitle: "Ecommerce Ops 产品白皮书",
    description: "面向企业经营者、潜在客户与合作伙伴",
    paths: ["product/whitepaper/", "product/scenarios/", "cases/outcomes/", "product/learning/", "product/value/", "architecture/", "reference/verification/"],
  },
  {
    file: "user-manual.pdf",
    title: "用户操作手册",
    subtitle: "从交代第一项任务到持续运营",
    description: "面向电商、外贸、销售、营销人员与 Agent 主机用户",
    paths: ["guide/"],
  },
];

const chrome = process.env.DOCS_CHROME || (process.platform === "darwin"
  ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" : "chromium");

await new Promise((done) => server.listen(0, "127.0.0.1", done));
const origin = "http://127.0.0.1:" + server.address().port;
const stylesheet = await readFile(new URL("./print.css", import.meta.url), "utf8");
const out = resolve(site, "downloads");
await mkdir(out, { recursive: true });
await writeFile(resolve(out, "version.json"), JSON.stringify(version, null, 2) + "\n");
let browser;
const endpoint = process.env.DOCS_CHROME_URL;
try {
  browser = endpoint ? await puppeteer.connect({ browserURL: endpoint }) : await puppeteer.launch({ executablePath: chrome, headless: true,
    userDataDir: resolve(".runtime/docs/print-profile"),
    args: ["--disable-dev-shm-usage", ...(process.env.DOCS_CHROME_ARGS || "").split(" ").filter(Boolean)],
  });
  const source = await browser.newPage();
  const print = await browser.newPage();
  await source.bringToFront();
  let diagrams = 0;
  for (const path of Object.keys(sources)) {
    const response = await source.goto(origin + "/" + path);
    if (!response.ok()) throw new Error(`Cannot load ${path}`);
    await source.waitForFunction(() => document.documentElement.dataset.diagramsReady === "true", { polling: 100 });
    diagrams += await source.evaluate(() => document.querySelectorAll(".mermaid svg").length);
    await source.evaluate(() => document.querySelectorAll(".md-content img").forEach((image) => { image.loading = "eager"; }));
    await source.waitForFunction(() => [...document.querySelectorAll(".md-content img")].every((image) => image.complete), { polling: 100 });
    const errors = await source.evaluate(() => [...document.querySelectorAll(".mermaid, .md-content img")].filter((node) =>
      node.matches("img") ? node.complete && !node.naturalWidth : !node.querySelector("svg") || node.querySelector(".error-icon")
    ).map((node) => node.getAttribute("src") || node.textContent.slice(0, 80)));
    if (errors.length) throw new Error(`${path}: ${errors.join(", ")}`);
  }
  console.log(`${diagrams} Mermaid diagrams rendered`);
  await source.bringToFront();
  for (const edition of editions) {
    const sections = [];
    for (const [index, path] of edition.paths.entries()) {
      await source.goto(origin + "/" + path, { waitUntil: "networkidle0" });
      await source.waitForFunction(() => document.documentElement.dataset.diagramsReady === "true", { polling: 100 });
      const fragment = await source.evaluate((index, paths, sources, commit) => {
        const article = document.querySelector(".md-content__inner").cloneNode(true);
        article.querySelectorAll(".headerlink, .md-clipboard").forEach((node) => node.remove());
        for (const node of article.querySelectorAll("[id]")) node.id = `p${index}-${node.id}`;
        for (const node of article.querySelectorAll("svg *")) {
          for (const attribute of [...node.attributes]) {
            let value = attribute.value.replace(/url\((?:[^)]*?)#([^)]+)\)/g, `url(#p${index}-$1)`);
            if (attribute.localName === "href" && value.startsWith("#")) value = `#p${index}-${value.slice(1)}`;
            if (value !== attribute.value) node.setAttributeNS(attribute.namespaceURI, attribute.name, value);
          }
        }
        for (const style of article.querySelectorAll("svg style")) {
          style.textContent = style.textContent.replace(/#(mermaid-)/g, `#p${index}-$1`);
        }
        for (const link of article.querySelectorAll("a[href]")) {
          const url = new URL(link.getAttribute("href"), location.href);
          if (url.origin !== location.origin) continue;
          const target = paths.indexOf(url.pathname.slice(1));
          if (target >= 0) {
            link.setAttribute("href", url.hash ? `#p${target}-${decodeURIComponent(url.hash.slice(1))}` : `#section-${target}`);
          } else if (url.pathname.startsWith("/downloads/")) {
            link.hidden = true;
          } else {
            const source = sources[url.pathname.slice(1)];
            if (!source) throw new Error("Missing source mapping for " + url.pathname);
            link.href = "https://github.com/yabby-groups/ecommerce-ops/blob/" +
              commit + "/docs/" + source + url.hash;
          }
        }
        for (const image of article.querySelectorAll("img[src]")) {
          image.src = new URL(image.getAttribute("src"), location.href).href;
          image.removeAttribute("srcset");
          image.loading = "eager";
        }
        const headings = [...article.querySelectorAll("h1, h2")].map(({ id, textContent }) => ({ id, text: textContent.trim() }));
        const failedDiagrams = [...article.querySelectorAll(".mermaid")].filter((item) =>
          !item.querySelector("svg") || item.querySelector(".error-icon")).length;
        return { html: article.innerHTML, headings, failedDiagrams };
      }, index, edition.paths, sources, commit);
      if (fragment.failedDiagrams) throw new Error(`Invalid Mermaid in ${path}`);
      sections.push(fragment);
    }
    await print.setContent('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><body></body></html>');
    await print.addStyleTag({ content: stylesheet });
    await print.evaluate(({ title, subtitle, description, file }, sections, version, coverImage) => {
      document.title = subtitle;
      const element = (tag, text) => Object.assign(document.createElement(tag), { textContent: text });
      const cover = element("section", "");
      cover.className = "cover";
      cover.append(element("p", "Ecommerce Ops 产品与实践指南"), element("h1", title), element("h2", subtitle), element("p", description));
      const image = element("img", "");
      image.src = coverImage;
      image.alt = "企业数字团队工作场景示意";
      cover.append(image);
      const edition = element("p", "文档 V" + version.edition + " · " + version.commit.slice(0, 12) + (version.dirty ? " · 本地预览" : ""));
      edition.className = "edition";
      cover.append(edition);
      const toc = element("nav", "");
      toc.className = "toc";
      const list = element("ol", "");
      const linkTo = (label, id) => Object.assign(element("a", label), { href: "#" + id });
      toc.append(element("h1", "目录"), list);
      document.body.append(cover, toc);
      for (const [index, { html, headings }] of sections.entries()) {
        const item = element("li", "");
        item.append(linkTo(headings[0].text, "section-" + index));
        const chapters = element("ul", "");
        for (const { id, text } of headings.slice(1).filter(({ id }) => id && !id.endsWith("-downloads"))) {
          const chapter = element("li", "");
          chapter.append(linkTo(text, id));
          chapters.append(chapter);
        }
        if (file === "user-manual.pdf" && chapters.childElementCount) item.append(chapters);
        list.append(item);
        const section = element("section", "");
        section.id = "section-" + index;
        section.className = "section";
        if (file === "whitepaper.pdf" && index === 2) section.classList.add("outcomes");
        section.innerHTML = html;
        document.body.append(section);
      }
    }, edition, sections, version, origin + "/assets/team-workbench.svg");
    await print.waitForFunction(() => Array.from(document.images).every((image) => image.complete), { polling: 100 });
    const broken = await print.evaluate(() => Array.from(document.images).filter((image) => image.naturalWidth === 0).map((image) => image.src));
    if (broken.length) throw new Error("Missing images: " + broken.join(", "));
    await print.evaluate(() => document.fonts.ready.then(() => true));
    await print.pdf({
      path: resolve(out, edition.file),
      preferCSSPageSize: true,
      printBackground: true,
      displayHeaderFooter: true,
      headerTemplate: "<span></span>",
      footerTemplate: '<div style="font:9px sans-serif;color:#425963;text-align:center;width:100%">Ecommerce Ops　·　<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
      outline: true,
    });
  }
  await source.close();
  await print.close();
} finally {
  if (endpoint && browser) browser.disconnect();
  else if (browser) await browser.close();
  server.close();
}
