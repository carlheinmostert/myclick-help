"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");

const appScript = fs.readFileSync(path.join(__dirname, "../web/app.js"), "utf8");

const samplePack = {
  version: "test-nav",
  hubs: [
    {
      id: "getting-oriented",
      title: "Getting oriented",
      introHtml: "<p>Start here.</p>",
      atomIds: ["what-myclick-is", "what-is-a-click", "account-one-human"],
    },
    {
      id: "photographing",
      title: "Photographing",
      introHtml: "<p>Capture.</p>",
      atomIds: ["mode-a"],
    },
  ],
  articles: [
    {
      id: "getting-started",
      title: "Getting started with myClick",
      summary: "A short reading path.",
      atomIds: ["what-myclick-is", "what-is-a-click", "account-one-human"],
    },
  ],
  atoms: [
    {
      id: "what-myclick-is",
      title: "What myClick is",
      summary: "Camera for your people.",
      hubs: ["getting-oriented"],
      bodyHtml: "<p>Body one.</p>",
      contentHash: "a",
    },
    {
      id: "what-is-a-click",
      title: "What is a Click?",
      summary: "Private circle.",
      hubs: ["getting-oriented"],
      bodyHtml: "<p>Body two.</p>",
      contentHash: "b",
    },
    {
      id: "account-one-human",
      title: "One human, one account",
      summary: "One account.",
      hubs: ["getting-oriented"],
      bodyHtml: "<p>Body three.</p>",
      contentHash: "c",
    },
    {
      id: "mode-a",
      title: "Mode A",
      summary: "Capture.",
      hubs: ["photographing"],
      bodyHtml: "<p>Mode A body.</p>",
      contentHash: "d",
    },
  ],
  diagrams: [],
  glossary: [],
};

function response(value) {
  return {
    ok: true,
    status: 200,
    async json() {
      return value;
    },
  };
}

function mountShell(html, url) {
  const dom = new JSDOM(html, {
    url,
    pretendToBeVisual: true,
    runScripts: "outside-only",
  });
  const { window } = dom;
  window.fetch = async (requestUrl) => {
    const request = new URL(requestUrl, window.location.href);
    if (request.pathname.endsWith("latest.json")) {
      return response({ version: "test-nav", url: "pack.json" });
    }
    return response(samplePack);
  };
  window.eval(appScript);
  return { dom, window };
}

test("home toggle swaps hubs and reading paths without stacking both", async () => {
  const { dom, window } = mountShell(
    `<!doctype html><html><body>
      <div class="help-shell">
        <div class="help-segment" role="tablist">
          <button type="button" id="tab-hubs" data-mode="hubs" aria-pressed="true" aria-controls="hub-grid">Hubs</button>
          <button type="button" id="tab-paths" data-mode="paths" aria-pressed="false" aria-controls="article-list">Reading paths</button>
        </div>
        <section id="hubs">
          <p class="help-panel-label" id="panel-label">Browse by hub</p>
          <ul class="hub-grid" id="hub-grid"></ul>
          <ul class="hub-grid path-grid" id="article-list" hidden></ul>
        </section>
        <code id="pack-label"></code>
      </div>
    </body></html>`,
    "http://127.0.0.1:8765/index.html"
  );

  await window.HelpApp.mountIndex();

  const hubs = window.document.getElementById("hub-grid");
  const paths = window.document.getElementById("article-list");
  assert.equal(hubs.hidden, false);
  assert.equal(paths.hidden, true);
  assert.equal(hubs.querySelectorAll(".hub-tile").length, 2);
  assert.match(
    hubs.querySelector(".hub-tile").getAttribute("href"),
    /atom\.html\?id=what-myclick-is&hub=getting-oriented/
  );
  assert.equal(
    hubs.querySelector(".hub-tile").dataset.hubId,
    "getting-oriented"
  );

  window.document.getElementById("tab-paths").click();
  assert.equal(hubs.hidden, true);
  assert.equal(paths.hidden, false);
  assert.equal(window.document.getElementById("panel-label").textContent, "Reading paths");
  assert.equal(paths.querySelectorAll(".path-tile").length, 1);
  assert.match(
    paths.querySelector(".path-tile").getAttribute("href"),
    /atom\.html\?id=what-myclick-is&article=getting-started/
  );
  assert.match(window.location.search, /mode=paths/);

  window.document.getElementById("tab-hubs").click();
  assert.equal(hubs.hidden, false);
  assert.equal(paths.hidden, true);
  dom.window.close();
});

test("atom with hub context renders outline and preserves parent in sibling links", async () => {
  const { dom, window } = mountShell(
    `<!doctype html><html><body>
      <div class="help-shell" id="help-shell">
        <div class="help-topbar">
          <nav class="help-nav"></nav>
          <button type="button" class="help-outline-toggle" id="outline-toggle" hidden>In this hub</button>
        </div>
        <div class="help-body" id="help-body">
          <aside class="help-outline-rail" id="outline-rail" hidden></aside>
          <main class="help-main" id="main"><p>Loading…</p></main>
        </div>
      </div>
      <div class="help-drawer-backdrop" id="outline-drawer-backdrop" hidden></div>
      <aside class="help-outline-drawer" id="outline-drawer" aria-hidden="true">
        <div class="help-drawer-head">
          <strong id="outline-drawer-title">In this hub</strong>
          <button type="button" id="outline-drawer-close">Close</button>
        </div>
        <div id="outline-drawer-body"></div>
      </aside>
    </body></html>`,
    "http://127.0.0.1:8765/atom.html?id=what-is-a-click&hub=getting-oriented"
  );

  await window.HelpApp.mountAtom();

  const shell = window.document.getElementById("help-shell");
  assert.ok(shell.classList.contains("has-outline"));
  const rail = window.document.getElementById("outline-rail");
  assert.equal(rail.hidden, false);
  const links = rail.querySelectorAll(".help-outline a");
  assert.equal(links.length, 3);
  assert.ok(links[1].classList.contains("is-active"));
  assert.match(links[0].getAttribute("href"), /hub=getting-oriented/);
  assert.match(links[2].getAttribute("href"), /id=account-one-human&hub=getting-oriented/);
  assert.match(window.document.getElementById("main").textContent, /What is a Click/);
  dom.window.close();
});

test("reading path shows ordered steps and prev/next", async () => {
  const { dom, window } = mountShell(
    `<!doctype html><html><body>
      <div class="help-shell" id="help-shell">
        <div class="help-topbar">
          <nav class="help-nav"></nav>
          <button type="button" class="help-outline-toggle" id="outline-toggle" hidden></button>
        </div>
        <div class="help-body" id="help-body">
          <aside class="help-outline-rail" id="outline-rail" hidden></aside>
          <main class="help-main" id="main"></main>
        </div>
      </div>
      <div id="outline-drawer-backdrop" hidden></div>
      <aside id="outline-drawer" aria-hidden="true">
        <strong id="outline-drawer-title"></strong>
        <button type="button" id="outline-drawer-close">Close</button>
        <div id="outline-drawer-body"></div>
      </aside>
    </body></html>`,
    "http://127.0.0.1:8765/atom.html?id=what-is-a-click&article=getting-started"
  );

  await window.HelpApp.mountAtom();

  assert.ok(window.document.getElementById("help-shell").classList.contains("is-path"));
  const steps = window.document.querySelectorAll("#outline-rail .help-outline a .step");
  assert.equal(steps.length, 3);
  const nav = window.document.querySelector(".help-path-nav");
  assert.ok(nav);
  assert.match(nav.textContent, /Previous/);
  assert.match(nav.textContent, /Next step/);
  assert.match(
    nav.querySelector("a.is-accent").getAttribute("href"),
    /id=account-one-human&article=getting-started/
  );
  dom.window.close();
});

test("mobile outline drawer opens and closes", async () => {
  const { dom, window } = mountShell(
    `<!doctype html><html><body>
      <div class="help-shell" id="help-shell">
        <div class="help-topbar">
          <nav class="help-nav"></nav>
          <button type="button" class="help-outline-toggle" id="outline-toggle" hidden>In this hub</button>
        </div>
        <div class="help-body" id="help-body">
          <aside class="help-outline-rail" id="outline-rail" hidden></aside>
          <main class="help-main" id="main"></main>
        </div>
      </div>
      <div class="help-drawer-backdrop" id="outline-drawer-backdrop" hidden></div>
      <aside class="help-outline-drawer" id="outline-drawer" aria-hidden="true">
        <div class="help-drawer-head">
          <strong id="outline-drawer-title">In this hub</strong>
          <button type="button" id="outline-drawer-close">Close</button>
        </div>
        <div id="outline-drawer-body"></div>
      </aside>
    </body></html>`,
    "http://127.0.0.1:8765/atom.html?id=what-myclick-is&hub=getting-oriented"
  );

  await window.HelpApp.mountAtom();

  const toggle = window.document.getElementById("outline-toggle");
  const drawer = window.document.getElementById("outline-drawer");
  const backdrop = window.document.getElementById("outline-drawer-backdrop");
  assert.equal(toggle.hidden, false);
  assert.equal(toggle.textContent, "In this hub");

  toggle.click();
  assert.ok(drawer.classList.contains("is-open"));
  assert.equal(drawer.getAttribute("aria-hidden"), "false");
  assert.equal(backdrop.hidden, false);

  window.document.getElementById("outline-drawer-close").click();
  assert.equal(drawer.classList.contains("is-open"), false);
  assert.equal(drawer.getAttribute("aria-hidden"), "true");

  toggle.click();
  backdrop.click();
  assert.equal(drawer.classList.contains("is-open"), false);
  dom.window.close();
});

test("deep link without parent infers primary hub outline", async () => {
  const { dom, window } = mountShell(
    `<!doctype html><html><body>
      <div class="help-shell" id="help-shell">
        <div class="help-topbar">
          <nav class="help-nav"></nav>
          <button type="button" id="outline-toggle" hidden></button>
        </div>
        <div class="help-body" id="help-body">
          <aside id="outline-rail" class="help-outline-rail" hidden></aside>
          <main id="main" class="help-main"></main>
        </div>
      </div>
      <div id="outline-drawer-backdrop" hidden></div>
      <aside id="outline-drawer" aria-hidden="true">
        <strong id="outline-drawer-title"></strong>
        <button type="button" id="outline-drawer-close">Close</button>
        <div id="outline-drawer-body"></div>
      </aside>
    </body></html>`,
    "http://127.0.0.1:8765/atom.html?id=what-is-a-click"
  );

  await window.HelpApp.mountAtom();

  assert.ok(window.document.getElementById("help-shell").classList.contains("has-outline"));
  assert.match(
    window.document.querySelector(".help-outline a.is-active").getAttribute("href"),
    /hub=getting-oriented/
  );
  dom.window.close();
});

test("atomHrefInContext helper encodes hub and article parents", () => {
  const { dom, window } = mountShell(
    "<!doctype html><html><body></body></html>",
    "http://127.0.0.1:8765/index.html"
  );
  const hooks = window.HelpApp._test;
  assert.equal(
    hooks.atomHrefInContext("what-is-a-click", { kind: "hub", id: "getting-oriented" }),
    "atom.html?id=what-is-a-click&hub=getting-oriented"
  );
  assert.equal(
    hooks.atomHrefInContext("what-is-a-click", { kind: "article", id: "getting-started" }),
    "atom.html?id=what-is-a-click&article=getting-started"
  );
  dom.window.close();
});
