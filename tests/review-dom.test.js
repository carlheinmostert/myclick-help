"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");
const Core = require("../web/review-core");
const fixtures = require("./fixtures/review-comparisons.json");

const appScript = fs.readFileSync(path.join(__dirname, "../web/app.js"), "utf8");
const reviewScript = fs.readFileSync(path.join(__dirname, "../web/review.js"), "utf8");
const reviewCss = fs.readFileSync(path.join(__dirname, "../web/help-theme.css"), "utf8");

function response(value, ok = true) {
  return {
    ok,
    status: ok ? 200 : 500,
    async json() {
      return value;
    },
  };
}

function emptyAtomActions(atomId) {
  return {
    actions: {
      atomId: atomId || "atom",
      build: {
        enabled: false,
        reason: "No open Fix this threads awaiting the agent on this topic.",
        status: null,
        statusLabel: null,
        issueNumbers: [],
        requestId: null,
        timing: "Usually ~10–15 minutes — refresh when Ready appears. Not a five-minute guarantee.",
        hint: "Handle open Fix this comments on this topic: draft a Help PR + preview so you can Show changes. Does not publish live. Usually ~10–15 minutes — refresh when Ready appears.",
        cancelEnabled: false,
        cancelHint:
          "Cancel the queued or in-progress Build for this topic and take the turn back. Open Fix this threads stay In review.",
      },
      publish: {
        enabled: false,
        reason: "No approved (closed) Fix this batch with a Help PR is ready to publish for this topic.",
        status: null,
        statusLabel: null,
        issueNumbers: [],
        pullRequest: null,
        requestId: null,
        timing: "Usually ~3–8 minutes after Publish starts.",
        hint: "Ship the approved Help batch for this topic to live Help. Only after you’ve resolved the Ready threads. Usually ~3–8 minutes.",
      },
      discussQueued: [],
    },
    requests: [],
  };
}

function comparisonResponse(fixture, afterOverride) {
  const after = arguments.length > 1 ? afterOverride : fixture.after;
  return {
    comparison: {
      schemaVersion: 1,
      batchId: "review-dom-test",
      atomId: fixture.atomId,
      issueNumber: fixture.issueNumber,
      pullRequest: {
        number: fixture.issueNumber === 8 ? 12 : 15,
        url: "https://github.com/carlheinmostert/myclick-help/pull/1",
      },
      preview: {
        baseUrl: "https://preview.example",
        packUrl: "https://preview.example/help/pack/pack.json",
        packSha256: "e".repeat(64),
      },
      commits: { base: "a".repeat(40), head: "b".repeat(40) },
      before: {
        source: fixture.issueNumber === 16 ? "not-present" : "comment-created",
        atom: fixture.before,
      },
      after: after ? { atom: after } : null,
    },
    thread: {
      number: fixture.issueNumber,
      state: "open",
      stateLabel: "Ready for your review",
      awaitingCarl: true,
      url: "https://github.com/carlheinmostert/myclick-help/issues/" + fixture.issueNumber,
      createdAt: "2026-07-10T08:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: fixture.atomId,
        blockId: (fixture.after.blocks[0] || {}).id || "new-atom",
        type: "fix-this",
        quote: "Review this atom",
        comment: "Please review the updated atom.",
        originalSnapshot: "Before",
      },
      comments: [],
    },
  };
}

function afterAtomResponse(fixture, afterOverride) {
  const after = arguments.length > 1 ? afterOverride : fixture.after;
  return {
    atom: after,
    issueNumber: fixture.issueNumber,
    atomId: fixture.atomId,
    source: "comparison-after",
  };
}

function newAtomDashboard() {
  return {
    baselines: {},
    threads: [{
      atomId: "navigating-the-app",
      blockId: "b-123456789abc",
      number: 16,
      state: "open",
      ready: true,
      awaitingCarl: true,
      awaitingAgent: false,
      targetAtom: {
        id: "navigating-the-app",
        title: "Navigating the app",
        hubs: ["getting-oriented"],
        articles: ["getting-started"],
      },
      annotation: {
        atomId: "navigating-the-app",
        blockId: "b-123456789abc",
        type: "fix-this",
      },
    }],
  };
}

async function mountReviewHierarchy(url, html, enabled = true, dashboard = null) {
  const dom = new JSDOM("<!doctype html><html><body>" + html + "</body></html>", {
    url,
    pretendToBeVisual: true,
    runScripts: "outside-only",
  });
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  window.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  window.HTMLDialogElement.prototype.close = function () {
    this.open = false;
    this.dispatchEvent(new window.Event("close"));
  };
  window.sessionStorage.setItem("helpReviewEnabled", String(enabled));
  const calls = [];
  window.fetch = async (requestUrl) => {
    const action = new URL(requestUrl, window.location.href).searchParams.get("action");
    calls.push(action);
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "item") return response({ threads: [], baseline: null });
    if (action === "dashboard") return response(dashboard || newAtomDashboard());
    if (action === "atom-actions") return response(emptyAtomActions());
    return response({ error: "Unexpected action " + action }, false);
  };
  window.eval(reviewScript);
  const pack = {
    version: "test",
    hubs: [{
      id: "getting-oriented",
      title: "Getting oriented",
      atomIds: ["first-open", "joining-a-click"],
    }],
    articles: [{
      id: "getting-started",
      title: "Getting started",
      atomIds: ["first-open", "joining-a-click"],
    }],
    diagrams: [],
    atoms: [
      { id: "first-open", title: "First open", hubs: ["getting-oriented"], contentHash: "a".repeat(64) },
      { id: "joining-a-click", title: "Joining a Click", hubs: ["getting-oriented"], contentHash: "b".repeat(64) },
    ],
  };
  window.document.dispatchEvent(
    new window.CustomEvent("help:mounted", { detail: { pack } })
  );
  if (enabled) {
    await waitFor(
      () => window.document.querySelector(
        ".review-new-content, .review-new-content-item, .review-eye-status, .review-alert-badge"
      ),
      "Review hierarchy did not render"
    );
  } else {
    await waitFor(() => calls.includes("session"), "Session check did not complete");
    await new Promise((resolve) => setTimeout(resolve, 10));
  }
  return { dom, window, calls };
}

async function waitFor(check, message) {
  const deadline = Date.now() + 2000;
  while (Date.now() < deadline) {
    const value = check();
    if (value) return value;
    await new Promise((resolve) => setTimeout(resolve, 5));
  }
  throw new Error(message || "Timed out waiting for DOM state");
}

async function mountComparison(fixture, options = {}) {
  const url = new URL("http://127.0.0.1:8767/atom.html");
  url.searchParams.set("id", fixture.atomId);
  url.searchParams.set("review", "1");
  url.searchParams.set("issue", String(fixture.issueNumber));
  if (options.compareMode) url.searchParams.set("compareMode", options.compareMode);
  const dom = new JSDOM(
    "<!doctype html><html><head><style>" + reviewCss + "</style></head>" +
      "<body><main id=\"main\"><p data-help-block-id=\"current\">Current atom</p></main></body></html>",
    {
      url: url.href,
      pretendToBeVisual: true,
      runScripts: "outside-only",
    }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  window.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  window.HTMLDialogElement.prototype.close = function () {
    this.open = false;
    this.dispatchEvent(new window.Event("close"));
  };
  window.sessionStorage.setItem("helpReviewEnabled", "true");
  let comparisonCalls = 0;
  const requests = [];
  let createdThread = null;
  window.fetch = async (requestUrl, init = {}) => {
    const request = new URL(requestUrl, window.location.href);
    const action = request.searchParams.get("action");
    requests.push({
      action,
      method: init.method || "GET",
      body: init.body ? JSON.parse(init.body) : null,
    });
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "comparison") {
      comparisonCalls += 1;
      const value = Object.hasOwn(options, "after")
        ? comparisonResponse(fixture, options.after)
        : comparisonResponse(fixture);
      return response(value);
    }
    if (action === "item") {
      return response({ threads: createdThread ? [createdThread] : [], baseline: null });
    }
    if (action === "dashboard") {
      return response({
        threads: createdThread ? [{
          number: createdThread.number,
          state: "open",
          awaitingAgent: true,
          annotation: createdThread.annotation,
        }] : [],
        baselines: {},
      });
    }
    if (action === "create-thread" && init.method === "POST") {
      createdThread = {
        number: 99,
        state: "open",
        stateLabel: "Awaiting agent",
        awaitingAgent: true,
        awaitingCarl: false,
        url: "https://github.com/carlheinmostert/myclick-help/issues/99",
        createdAt: "2026-07-10T09:00:00Z",
        author: { login: "reviewer", association: "owner" },
        annotation: {
          atomId: fixture.atomId,
          blockId: JSON.parse(init.body).blockId,
          type: JSON.parse(init.body).type,
          quote: JSON.parse(init.body).quote,
          comment: JSON.parse(init.body).comment,
          originalSnapshot: JSON.parse(init.body).originalSnapshot,
          reviewContext: {
            kind: "comparison-after",
            parentIssueNumber: fixture.issueNumber,
          },
        },
        comments: [],
      };
      return response({ number: 99, url: createdThread.url, thread: createdThread });
    }
    if (action === "reply-thread" && init.method === "POST") {
      return response({ ok: true });
    }
    if (action === "atom-actions") {
      return response(emptyAtomActions(fixture.atomId));
    }
    return response({ error: "Unexpected test action " + action }, false);
  };
  window.eval(reviewScript);
  const pack = {
    version: "test",
    hubs: [],
    diagrams: [],
    atoms: [fixture.after],
  };
  window.document.dispatchEvent(
    new window.CustomEvent("help:mounted", { detail: { pack } })
  );
  const showChanges = await waitFor(
    () => window.document.querySelector("[data-review-show-changes]"),
    "Show changes control did not render"
  );
  if (options.compareMode) {
    window.sessionStorage.setItem("helpReviewComparisonMode", options.compareMode);
  }
  showChanges.click();
  await waitFor(
    () => window.document.querySelector(".review-comparison") ||
      window.document.querySelector('[role="alert"]'),
    "Comparison did not open or report an error"
  );
  const overlay = window.document.querySelector(".review-comparison");
  if (!overlay && options.after !== null) {
    throw new Error(window.document.querySelector('[role="alert"]').textContent);
  }
  return {
    dom,
    window,
    overlay,
    comparisonCalls: () => comparisonCalls,
    requests,
  };
}

function modeButton(overlay, mode) {
  return overlay.querySelector('[data-compare-mode="' + mode + '"]');
}

function pressEnter(window, button) {
  button.focus();
  const allowed = button.dispatchEvent(new window.KeyboardEvent("keydown", {
    key: "Enter",
    bubbles: true,
    cancelable: true,
  }));
  if (allowed) button.click();
}

test("existing atom buttons change rendered panes and keep conversation available", async () => {
  const mounted = await mountComparison(fixtures.existingAtom);
  const { window, overlay } = mounted;
  const panes = overlay.querySelector(".review-comparison-panes");
  const after = overlay.querySelector(".review-comparison-after");
  const inline = overlay.querySelector(".review-comparison-inline-host");
  const sync = overlay.querySelector(".review-sync-toggle input");
  const highlight = overlay.querySelector(".review-highlight-toggle input");

  assert.equal(overlay.dataset.mode, "updated-only");
  assert.equal(overlay.dataset.highlightChanges, "false");
  assert.equal(highlight.checked, false);
  assert.equal(modeButton(overlay, "updated-only").getAttribute("aria-pressed"), "true");
  assert.equal(overlay.querySelector(".review-comparison-before"), null);
  assert.ok(after);
  assert.equal(window.getComputedStyle(after).display, "grid");
  assert.equal(sync.disabled, true);
  assert.equal(overlay.querySelector(".review-sync-toggle").hidden, true);
  assert.equal(overlay.querySelector(".review-highlight-toggle").hidden, false);
  assert.equal(
    window.getComputedStyle(after.querySelector(".review-comparison-block.is-changed")).borderLeftWidth,
    "0px"
  );
  assert.equal(
    window.getComputedStyle(after.querySelector(".review-comparison-change-marker")).display,
    "none"
  );

  modeButton(overlay, "side-by-side").click();
  const before = overlay.querySelector(".review-comparison-before");
  assert.ok(before);
  assert.equal(window.getComputedStyle(before).display, "grid");
  assert.equal(window.getComputedStyle(after).display, "grid");
  assert.equal(modeButton(overlay, "side-by-side").getAttribute("aria-pressed"), "true");
  assert.equal(sync.disabled, false);
  assert.equal(overlay.querySelector(".review-highlight-toggle").hidden, true);

  modeButton(overlay, "inline").click();
  assert.equal(overlay.dataset.mode, "inline");
  assert.equal(window.getComputedStyle(panes).display, "none");
  assert.notEqual(window.getComputedStyle(inline).display, "none");
  assert.equal(modeButton(overlay, "inline").getAttribute("aria-pressed"), "true");
  assert.equal(modeButton(overlay, "side-by-side").getAttribute("aria-pressed"), "false");
  assert.equal(sync.disabled, true);
  assert.equal(overlay.querySelector(".review-sync-toggle").hidden, true);
  assert.equal(overlay.querySelector(".review-highlight-toggle").hidden, true);
  assert.ok(overlay.querySelector(".review-comparison-conversation textarea"));

  const statuses = Array.from(overlay.querySelectorAll(".review-inline-block"))
    .map((node) => node.getAttribute("aria-label"));
  assert.ok(statuses.some((label) => /Changed/.test(label)));
  assert.ok(statuses.some((label) => /Added/.test(label)));
  assert.ok(statuses.some((label) => /Deleted/.test(label)));
  assert.match(inline.textContent, /The chip/);
  assert.ok(inline.querySelector("ins"), "changed block has word-level addition");
  assert.ok(inline.querySelector("del"), "changed block has word-level deletion");

  pressEnter(window, modeButton(overlay, "updated-only"));
  assert.equal(window.getComputedStyle(before).display, "none");
  assert.notEqual(window.getComputedStyle(after).display, "none");
  assert.match(after.textContent, /After summary/);
  assert.doesNotMatch(after.textContent, /Before summary/);
  assert.equal(window.getComputedStyle(panes).gridTemplateColumns.replace(/\s/g, ""), "minmax(0,1fr)");
  assert.ok(after.querySelector(".review-comparison-change-marker"));
  assert.equal(modeButton(overlay, "updated-only").tagName, "BUTTON");
  assert.equal(modeButton(overlay, "updated-only").tabIndex, 0);

  modeButton(overlay, "side-by-side").click();
  assert.equal(sync.checked, true);
  assert.equal(sync.disabled, false);
  assert.equal(overlay.querySelector(".review-sync-toggle").hidden, false);
  mounted.dom.window.close();
});

test("comparison mode and sync preference survive conversation refresh", async () => {
  const mounted = await mountComparison(fixtures.existingAtom);
  let overlay = mounted.overlay;
  modeButton(overlay, "inline").click();
  assert.equal(new URL(mounted.window.location.href).searchParams.get("compareMode"), "inline");

  const form = overlay.querySelector(".review-reply-composer");
  form.querySelector("textarea").value = "Keep the mode while refreshing.";
  form.dispatchEvent(new mounted.window.Event("submit", { bubbles: true, cancelable: true }));
  await waitFor(() => mounted.comparisonCalls() === 2, "Comparison did not refresh");
  overlay = await waitFor(
    () => mounted.window.document.querySelector('.review-comparison[data-mode="inline"]'),
    "Inline mode was not restored"
  );
  assert.equal(modeButton(overlay, "inline").getAttribute("aria-pressed"), "true");
  assert.equal(overlay.querySelector(".review-sync-toggle input").checked, true);

  modeButton(overlay, "side-by-side").click();
  const sync = overlay.querySelector(".review-sync-toggle input");
  sync.checked = false;
  sync.dispatchEvent(new mounted.window.Event("change", { bubbles: true }));
  modeButton(overlay, "updated-only").click();
  modeButton(overlay, "side-by-side").click();
  assert.equal(sync.checked, false);
  mounted.dom.window.close();
});

test("new atom fixture renders one review item without per-row pins or change navigation", async () => {
  const mounted = await mountComparison(fixtures.newAtom, { compareMode: "inline" });
  const { overlay, window } = mounted;
  assert.equal(overlay.dataset.mode, "inline");
  const labels = Array.from(overlay.querySelectorAll(".review-inline-block[data-compare-index]"))
    .map((node) => node.getAttribute("aria-label"));
  assert.deepEqual(labels, ["Added block 1", "Added block 2"]);
  assert.match(overlay.querySelector(".review-comparison-inline-host").textContent, /Use the tab bar/);
  assert.match(overlay.textContent, /New content · 1 review item/);
  assert.equal(overlay.querySelectorAll(".review-comparison-pin").length, 0);
  assert.equal(overlay.querySelectorAll("[data-change-navigation]").length, 0);

  modeButton(overlay, "updated-only").click();
  const after = overlay.querySelector(".review-comparison-after");
  assert.match(after.textContent, /Move around myClick/);
  assert.doesNotMatch(after.textContent, /Before summary/);
  assert.equal(overlay.dataset.highlightChanges, "false");
  const added = after.querySelector(".review-comparison-block.is-added");
  assert.ok(added);
  assert.equal(window.getComputedStyle(added).borderLeftWidth, "0px");
  mounted.dom.window.close();
});

test("highlight changes toggle reveals Updated-only chrome and survives refresh", async () => {
  const mounted = await mountComparison(fixtures.existingAtom);
  let { window, overlay } = mounted;
  const highlight = overlay.querySelector(".review-highlight-toggle input");
  const after = overlay.querySelector(".review-comparison-after");
  const navigation = () => overlay.querySelectorAll("[data-change-navigation]");

  assert.equal(overlay.dataset.highlightChanges, "false");
  assert.equal(highlight.checked, false);
  assert.ok(Array.from(navigation()).every((button) => button.hidden));

  highlight.checked = true;
  highlight.dispatchEvent(new window.Event("change", { bubbles: true }));
  assert.equal(overlay.dataset.highlightChanges, "true");
  assert.equal(window.sessionStorage.getItem("helpReviewComparisonHighlight"), "true");
  assert.notEqual(
    window.getComputedStyle(after.querySelector(".review-comparison-block.is-changed")).borderLeftWidth,
    "0px"
  );
  assert.notEqual(
    window.getComputedStyle(after.querySelector(".review-comparison-change-marker")).display,
    "none"
  );
  assert.ok(Array.from(navigation()).every((button) => !button.hidden));

  const form = overlay.querySelector(".review-reply-composer");
  form.querySelector("textarea").value = "Keep highlight while refreshing.";
  form.dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));
  await waitFor(() => mounted.comparisonCalls() === 2, "Comparison did not refresh");
  overlay = await waitFor(
    () => mounted.window.document.querySelector('.review-comparison[data-mode="updated-only"]'),
    "Updated-only mode was not restored"
  );
  assert.equal(overlay.dataset.highlightChanges, "true");
  assert.equal(overlay.querySelector(".review-highlight-toggle input").checked, true);
  mounted.dom.window.close();
});

test("new atom Updated only stays clean until highlight is turned on", async () => {
  const mounted = await mountComparison(fixtures.newAtom);
  const { window, overlay } = mounted;
  const after = overlay.querySelector(".review-comparison-after");
  const highlight = overlay.querySelector(".review-highlight-toggle input");
  const addedBlocks = after.querySelectorAll(".review-comparison-block.is-added");
  assert.ok(addedBlocks.length >= 2);
  addedBlocks.forEach((block) => {
    assert.equal(window.getComputedStyle(block).borderLeftWidth, "0px");
  });

  highlight.checked = true;
  highlight.dispatchEvent(new window.Event("change", { bubbles: true }));
  assert.equal(overlay.dataset.highlightChanges, "true");
  assert.notEqual(
    window.getComputedStyle(after.querySelector(".review-comparison-block.is-added")).borderLeftWidth,
    "0px"
  );
  mounted.dom.window.close();
});

test("plain text is selection-first while durable diagrams keep contextual comments", async () => {
  const fixture = JSON.parse(JSON.stringify(fixtures.newAtom));
  fixture.after.diagramSnapshots = [
    {
      id: "app-navigation-ring",
      alt: "App navigation ring",
      svg: "<svg viewBox=\"0 0 10 10\"><title>App navigation ring</title><path d=\"M0 0h10v10z\"/></svg>",
      reviewBlockId: "b-123456789abc",
      contentHash: "a".repeat(64),
      hotspots: [{ x: 0, y: 0, w: 0.5, h: 0.5, label: "Open Clicks", atomId: "what-is-a-click" }],
    },
    {
      id: "floating-toolbar-anatomy",
      alt: "Floating toolbar anatomy",
      svg: "<svg viewBox=\"0 0 10 10\"><title>Floating toolbar anatomy</title><circle cx=\"5\" cy=\"5\" r=\"4\"/></svg>",
      reviewBlockId: "b-abcdefabcdef",
      contentHash: "b".repeat(64),
      hotspots: [],
    },
  ];
  const mounted = await mountComparison(fixture);
  const { window, overlay } = mounted;
  assert.equal(overlay.querySelector(".review-comparison-before"), null);
  const after = overlay.querySelector(".review-comparison-after");
  assert.equal(
    after.querySelector('[data-help-block-id="b-newatom000001"] .review-block-comment'),
    null
  );
  assert.equal(after.querySelectorAll(".diagram-wrap").length, 2);
  assert.equal(
    after.querySelectorAll('[data-help-media-identity^="diagram:"] .review-block-comment').length,
    2
  );
  assert.ok(after.querySelector('[data-help-media-identity="diagram:app-navigation-ring"] svg'));
  assert.ok(after.querySelector(".diagram-hotspot"));
  assert.match(after.textContent, /App navigation ring/);
  const diagramComment = after.querySelector(
    '[data-help-media-identity="diagram:app-navigation-ring"] .review-block-comment'
  );
  assert.equal(diagramComment.getAttribute("aria-label"), "Comment on App navigation ring");
  assert.equal(diagramComment.tabIndex, 0);

  const caption = after.querySelector(".diagram-caption");
  assert.ok(caption, "diagram caption must render");
  assert.equal(caption.tagName, "FIGCAPTION");
  assert.equal(caption.textContent.trim(), "App navigation ring");
  assert.ok(
    caption.closest("[data-help-block-id][data-help-media-identity]"),
    "caption must live inside the durable media review host"
  );
  const captionText = caption.firstChild;
  const captionRange = window.document.createRange();
  captionRange.setStart(captionText, 0);
  captionRange.setEnd(captionText, "App navigation".length);
  captionRange.getBoundingClientRect = () => ({ left: 60, bottom: 110 });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(captionRange);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const toolbar = window.document.querySelector(".review-selection-toolbar");
  assert.equal(toolbar.hidden, false, "selecting a diagram caption must open the toolbar");
  assert.deepEqual(
    Array.from(toolbar.querySelectorAll("button")).map((button) => button.textContent),
    ["Fix this", "Discuss this"]
  );

  const text = after.querySelector('[data-help-block-id="b-newatom000001"]').firstChild;
  const range = window.document.createRange();
  range.setStart(text, 4);
  range.setEnd(text, 15);
  range.getBoundingClientRect = () => ({ left: 50, bottom: 90 });
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  assert.equal(toolbar.hidden, false);
  assert.deepEqual(
    Array.from(toolbar.querySelectorAll("button")).map((button) => button.textContent),
    ["Fix this", "Discuss this"]
  );
  assert.equal(toolbar.style.position, "fixed");

  modeButton(overlay, "inline").click();
  assert.equal(
    overlay.querySelectorAll(".review-comparison-inline-host .diagram-wrap").length,
    2
  );
  modeButton(overlay, "updated-only").click();
  assert.equal(
    overlay.querySelectorAll(".review-comparison-after .diagram-wrap").length,
    2
  );
  assert.equal(
    mounted.requests.filter((request) => request.action === null).length,
    0,
    "durable diagrams must not fetch the expired preview"
  );
  mounted.dom.window.close();
});

test("comparison selection annotation posts trusted After target and refreshes overlay in place", async () => {
  const mounted = await mountComparison(fixtures.newAtom);
  const { window } = mounted;
  const overlay = mounted.overlay;
  modeButton(overlay, "updated-only").click();
  const sync = overlay.querySelector(".review-sync-toggle input");
  sync.checked = false;
  sync.dispatchEvent(new window.Event("change", { bubbles: true }));
  const text = overlay.querySelector(
    '.review-comparison-after [data-help-block-id="b-newatom000001"]'
  ).firstChild;
  const range = window.document.createRange();
  range.setStart(text, 4);
  range.setEnd(text, 15);
  range.getBoundingClientRect = () => ({ left: 50, bottom: 90 });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  window.document.querySelector(".review-selection-toolbar button").click();
  const composer = window.document.querySelector(".review-composer");
  composer.querySelector("textarea").value = "Clarify this navigation step.";
  composer.querySelector("form").dispatchEvent(
    new window.Event("submit", { bubbles: true, cancelable: true })
  );
  await waitFor(() => mounted.comparisonCalls() === 2, "Comparison did not refresh");
  const refreshed = await waitFor(
    () => window.document.querySelector('.review-comparison[data-mode="updated-only"]'),
    "Comparison did not remain open after creating a thread"
  );
  await waitFor(
    () => refreshed.querySelector('[data-issue="99"]'),
    "New child thread did not appear immediately"
  );
  const request = mounted.requests.find((entry) => entry.action === "create-thread");
  assert.deepEqual({
    parentIssueNumber: request.body.parentIssueNumber,
    comparisonSide: request.body.comparisonSide,
    atomId: request.body.atomId,
    blockId: request.body.blockId,
  }, {
    parentIssueNumber: 16,
    comparisonSide: "after",
    atomId: "navigating-the-app",
    blockId: "b-newatom000001",
  });
  assert.equal(refreshed.querySelector(".review-sync-toggle input").checked, false);
  mounted.dom.window.close();
});

test("inline and mobile After text stays selection-commentable while Before is inert", async () => {
  const mounted = await mountComparison(fixtures.existingAtom);
  const { window, overlay } = mounted;
  modeButton(overlay, "inline").click();
  const inlineBlock = overlay.querySelector(
    '.review-comparison-inline-host [data-help-block-id="b-change000001"]'
  );
  assert.equal(inlineBlock.querySelector(".review-block-comment"), null);
  assert.equal(inlineBlock.dataset.helpReviewControl, "1");

  Object.defineProperty(window, "innerWidth", { configurable: true, value: 540 });
  modeButton(overlay, "side-by-side").click();
  overlay.querySelector('[data-mobile-side="after"]').click();
  assert.equal(overlay.dataset.mobileSide, "after");
  assert.equal(overlay.querySelector(".review-comparison-after").hidden, false);
  assert.equal(overlay.querySelector(".review-comparison-after .review-block-comment"), null);
  assert.ok(overlay.querySelector(".review-comparison-after [data-help-review-control='1']"));
  assert.equal(overlay.querySelector(".review-comparison-before .review-block-comment"), null);
  mounted.dom.window.close();
});

test("existing atom change markers and navigation stay neutral and useful", async () => {
  const mounted = await mountComparison(fixtures.existingAtom);
  const { window, overlay } = mounted;
  const highlight = overlay.querySelector(".review-highlight-toggle input");
  highlight.checked = true;
  highlight.dispatchEvent(new window.Event("change", { bubbles: true }));
  const markers = overlay.querySelectorAll(".review-comparison-change-marker");
  assert.ok(markers.length > 0);
  assert.equal(overlay.querySelectorAll(".review-comparison-pin").length, 0);
  assert.doesNotMatch(markers[0].getAttribute("aria-label"), /comment|conversation|unresolved/i);
  const navigation = overlay.querySelectorAll("[data-change-navigation]");
  assert.equal(navigation.length, 2);
  assert.equal(navigation[0].disabled, false);
  assert.equal(navigation[1].disabled, false);
  assert.ok(Array.from(navigation).every((button) => !button.hidden));
  mounted.dom.window.close();
});

test("highlight-off CSS suppresses Updated-only change chrome", () => {
  assert.match(reviewCss, /data-highlight-changes="true"/);
  assert.match(reviewCss, /data-mode="updated-only"/);
  assert.match(reviewCss, /\.review-highlight-toggle/);
});

test("contextual comment CSS supports keyboard, hover, and coarse pointers", () => {
  assert.match(reviewCss, /\.review-media-comment/);
  assert.match(reviewCss, /:focus-within/);
  assert.match(reviewCss, /@media\s*\(hover:\s*none\),\s*\(pointer:\s*coarse\)/);
  assert.match(reviewCss, /min-width:\s*44px/);
  assert.match(reviewCss, /min-height:\s*44px/);
});

test("quote highlight CSS uses luminous yellow with dark text", () => {
  assert.match(reviewCss, /mark\.review-quote-highlight/);
  assert.match(reviewCss, /--review-fix-soft:\s*#ffe566/);
  assert.match(reviewCss, /--review-fix-ink:\s*#1a1a18/);
  assert.match(reviewCss, /background:\s*#ffd12a/);
});

test("landing and hub expose preview-only content through the exact comparison link", async () => {
  const landing = await mountReviewHierarchy(
    "http://127.0.0.1:8767/index.html?review=1",
    '<main id="main"><div id="hubs"><a class="hub-tile" href="hub.html?id=getting-oriented">Getting oriented</a></div></main>'
  );
  assert.equal(landing.window.document.querySelector(".review-dashboard"), null);
  const section = landing.window.document.querySelector(".review-new-content");
  assert.equal(section.querySelector("h2").textContent, "New content");
  assert.match(section.textContent, /Navigating the app/);
  assert.match(section.textContent, /1 waiting/);
  assert.equal(
    section.querySelector("a").getAttribute("href"),
    "atom.html?id=navigating-the-app&review=1&issue=16"
  );
  assert.equal(
    landing.window.document.querySelector(".hub-tile .review-alert-badge").textContent,
    "1"
  );
  landing.dom.window.close();

  const hub = await mountReviewHierarchy(
    "http://127.0.0.1:8767/hub.html?id=getting-oriented&review=1&attention=1",
    '<main id="main"><h1>Getting oriented</h1><ul class="atom-list"></ul></main>'
  );
  assert.match(hub.window.document.querySelector(".review-new-content").textContent, /Navigating the app/);
  assert.equal(
    hub.window.document.querySelector(".review-new-content a").getAttribute("href"),
    "atom.html?id=navigating-the-app&review=1&issue=16"
  );
  hub.dom.window.close();
});

test("two-panel hub and path outlines inject new topics with review-state icons", async () => {
  const hubAtom = await mountReviewHierarchy(
    "http://127.0.0.1:8767/atom.html?id=first-open&hub=getting-oriented&review=1",
    [
      '<div id="help-shell" class="help-shell has-outline">',
      '<aside id="outline-rail">',
      '<ul class="help-outline">',
      '<li><a href="atom.html?id=first-open&hub=getting-oriented">First open</a></li>',
      '<li><a href="atom.html?id=joining-a-click&hub=getting-oriented">Joining a Click</a></li>',
      "</ul></aside>",
      '<main id="main"><h1>First open</h1></main>',
      "</div>",
    ].join("")
  );
  const hubLink = await waitFor(
    () => hubAtom.window.document.querySelector(
      '.help-outline a.review-new-content-item[href*="navigating-the-app"]'
    ),
    "New topic missing from hub outline"
  );
  assert.match(hubLink.textContent, /Navigating the app/);
  assert.ok(
    hubLink.querySelector('.review-eye-status[data-phase="your-turn"], .review-eye-status[data-phase="require-review"]'),
    "Require review / Your turn icon missing on injected hub outline row"
  );
  assert.ok(
    hubAtom.window.document.querySelector(
      '.help-outline a[href*="first-open"] .review-eye-status'
    ),
    "Existing hub outline rows need review-state icons"
  );
  hubAtom.dom.window.close();

  const pathAtom = await mountReviewHierarchy(
    "http://127.0.0.1:8767/atom.html?id=first-open&article=getting-started&review=1",
    [
      '<div id="help-shell" class="help-shell has-outline is-path">',
      '<aside id="outline-rail">',
      '<ul class="help-outline">',
      '<li><a href="atom.html?id=first-open&article=getting-started"><span class="step">4.</span>First open</a></li>',
      '<li><a href="atom.html?id=joining-a-click&article=getting-started"><span class="step">5.</span>Joining a Click</a></li>',
      "</ul></aside>",
      '<main id="main"><h1>First open</h1></main>',
      "</div>",
    ].join("")
  );
  const pathLink = await waitFor(
    () => pathAtom.window.document.querySelector(
      '.help-outline a.review-new-content-item[href*="navigating-the-app"]'
    ),
    "New topic missing from reading-path outline"
  );
  assert.match(pathLink.getAttribute("href") || "", /article=getting-started/);
  assert.ok(
    pathLink.querySelector('.review-eye-status[data-phase="your-turn"], .review-eye-status[data-phase="require-review"]')
  );
  pathAtom.dom.window.close();
});

test("waiting-for-agent preview atom stays in hub outline without Ready badge", async () => {
  const waitingDashboard = {
    baselines: {},
    threads: [{
      atomId: "navigating-the-app",
      blockId: "b-123456789abc",
      number: 54,
      state: "open",
      ready: false,
      awaitingCarl: false,
      awaitingAgent: true,
      targetAtom: {
        id: "navigating-the-app",
        title: "Navigating the app",
        hubs: ["getting-oriented"],
        articles: ["getting-started"],
      },
      annotation: {
        atomId: "navigating-the-app",
        blockId: "b-123456789abc",
        type: "fix-this",
      },
    }],
  };
  const mounted = await mountReviewHierarchy(
    "http://127.0.0.1:8767/atom.html?id=first-open&hub=getting-oriented&review=1",
    [
      '<div id="help-shell" class="help-shell has-outline">',
      '<aside id="outline-rail"><ul class="help-outline">',
      '<li><a href="atom.html?id=first-open&hub=getting-oriented">First open</a></li>',
      "</ul></aside>",
      '<main id="main"><h1>First open</h1></main></div>',
    ].join(""),
    true,
    waitingDashboard
  );
  const link = await waitFor(
    () => mounted.window.document.querySelector(
      '.help-outline a.review-new-content-item[href*="navigating-the-app"]'
    ),
    "Waiting preview atom missing from hub outline"
  );
  assert.ok(link.querySelector('.review-eye-status[data-phase="waiting-agent"]'));
  assert.equal(link.querySelector(".review-alert-badge"), null);
  mounted.dom.window.close();
});

test("In review Waiting for agent shows on outline when Fix this await agent", async () => {
  const reviewedDashboard = {
    baselines: {
      "navigating-the-app": {
        atomId: "navigating-the-app",
        status: "in-review",
        turn: "waiting-for-agent",
        contentHash: "a".repeat(64),
        blocks: [],
      },
    },
    threads: [
      {
        atomId: "navigating-the-app",
        blockId: "b-123456789abc",
        number: 54,
        state: "open",
        ready: false,
        awaitingCarl: false,
        awaitingAgent: true,
        targetAtom: {
          id: "navigating-the-app",
          title: "Navigating the app",
          hubs: ["getting-oriented"],
          articles: ["getting-started"],
        },
        annotation: {
          atomId: "navigating-the-app",
          blockId: "b-123456789abc",
          type: "fix-this",
        },
      },
    ],
  };
  const mounted = await mountReviewHierarchy(
    "http://127.0.0.1:8767/atom.html?id=first-open&hub=getting-oriented&review=1",
    [
      '<div id="help-shell" class="help-shell has-outline">',
      '<aside id="outline-rail"><ul class="help-outline">',
      '<li><a href="atom.html?id=first-open&hub=getting-oriented">First open</a></li>',
      "</ul></aside>",
      '<main id="main"><h1>First open</h1></main></div>',
    ].join(""),
    true,
    reviewedDashboard
  );
  const link = await waitFor(
    () => mounted.window.document.querySelector(
      '.help-outline a.review-new-content-item[href*="navigating-the-app"]'
    ),
    "In-review waiting atom missing from hub outline"
  );
  assert.ok(
    link.querySelector('.review-eye-status[data-phase="waiting-agent"]'),
    "Outline must show Waiting for agent while In review and Fix this await the agent"
  );
  assert.equal(
    link.querySelector('.review-eye-status[data-phase="require-review"]'),
    null
  );
  assert.equal(link.querySelector(".review-alert-badge"), null);
  mounted.dom.window.close();
});

test("new-atom landing hydrates After body without stuck loading shell", async () => {
  const fixture = fixtures.newAtom;
  const url = "http://127.0.0.1:8767/atom.html?id=navigating-the-app&review=1&issue=16";
  const dom = new JSDOM(
    "<!doctype html><html><body><main id=\"main\"></main></body></html>",
    { url, pretendToBeVisual: true, runScripts: "outside-only" }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  const pack = {
    version: "test",
    hubs: [{ id: "getting-oriented", title: "Getting oriented", atomIds: [] }],
    diagrams: [],
    atoms: [],
  };
  const calls = [];
  window.fetch = async (requestUrl) => {
    const request = new URL(requestUrl, window.location.href);
    if (!request.pathname.includes("/api/help-review")) {
      if (request.pathname.endsWith("latest.json")) {
        return response({ version: "test", url: "pack.json" });
      }
      return response(pack);
    }
    const action = request.searchParams.get("action");
    calls.push(action);
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "item") return response({ threads: [], baseline: null });
    if (action === "dashboard") return response(newAtomDashboard());
    if (action === "after-atom") return response(afterAtomResponse(fixture));
    if (action === "comparison") return response(comparisonResponse(fixture));
    if (action === "atom-actions") return response(emptyAtomActions(fixture.atomId));
    return response({ error: "Unexpected action " + action }, false);
  };
  window.eval(appScript);
  window.eval(reviewScript);
  await window.HelpApp.mountAtom();
  assert.doesNotMatch(window.document.body.textContent, /Topic not found/);
  const main = await waitFor(
    () => {
      const node = window.document.getElementById("main");
      if (node && /Use the tab bar to move around the app/.test(node.textContent)) {
        return node;
      }
      return null;
    },
    "After atom body did not replace the loading shell"
  );
  assert.doesNotMatch(main.textContent, /Loading review topic/);
  assert.match(main.textContent, /Navigating the app/);
  assert.match(main.textContent, /Move around myClick without losing your place/);
  assert.ok(calls.includes("after-atom"), "lean After hydration must be fetched");
  assert.equal(calls.includes("comparison"), false, "full comparison is deferred until Show changes");
  const showChanges = await waitFor(
    () => window.document.querySelector("[data-review-show-changes]"),
    "Show changes control did not render after After hydration"
  );
  assert.equal(window.document.querySelector(".review-comparison"), null);
  assert.ok(window.document.querySelector(".review-atom-actions"));
  assert.ok(
    window.document.querySelector('.review-eye-status[data-phase="your-turn"]'),
    "new atom with open Ready Fix this should show In review · Your turn"
  );
  assert.match(
    window.document.querySelector(".review-atom-actions").textContent,
    /Approve/
  );
  assert.doesNotMatch(
    window.document.querySelector(".review-atom-actions").textContent,
    /Mark reviewed/
  );
  assert.doesNotMatch(
    window.document.querySelector(".review-atom-actions").textContent,
    /\bPublish\b/
  );
  assert.match(
    window.document.querySelector(".review-atom-actions").textContent,
    /Browse all/
  );
  showChanges.click();
  const overlay = await waitFor(
    () => window.document.querySelector(".review-comparison"),
    "Preview-only comparison did not open from Show changes"
  );
  assert.equal(overlay.dataset.mode, "updated-only");
  assert.match(
    overlay.querySelector(".review-comparison-after").textContent,
    /Use the tab bar to move around the app/
  );
  modeButton(overlay, "side-by-side").click();
  assert.match(
    overlay.querySelector(".review-comparison-before").textContent,
    /Not present in your reviewed version/
  );
  dom.window.close();
});

test("new-atom landing fails loudly when After snapshot is missing", async () => {
  const url = "http://127.0.0.1:8767/atom.html?id=navigating-the-app&review=1&issue=16";
  const dom = new JSDOM(
    "<!doctype html><html><body><main id=\"main\"></main></body></html>",
    { url, pretendToBeVisual: true, runScripts: "outside-only" }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  const pack = {
    version: "test",
    hubs: [{ id: "getting-oriented", title: "Getting oriented", atomIds: [] }],
    diagrams: [],
    atoms: [],
  };
  window.fetch = async (requestUrl) => {
    const request = new URL(requestUrl, window.location.href);
    if (!request.pathname.includes("/api/help-review")) {
      if (request.pathname.endsWith("latest.json")) {
        return response({ version: "test", url: "pack.json" });
      }
      return response(pack);
    }
    const action = request.searchParams.get("action");
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "item") return response({ threads: [], baseline: null });
    if (action === "dashboard") return response(newAtomDashboard());
    if (action === "after-atom") {
      return response({
        error: "This Ready-for-review thread has no durable comparison After atom.",
      }, false);
    }
    if (action === "comparison") {
      return response({
        error: "This Ready-for-review thread has no durable comparison snapshot.",
      }, false);
    }
    if (action === "atom-actions") return response(emptyAtomActions("navigating-the-app"));
    return response({ error: "Unexpected action " + action }, false);
  };
  window.eval(appScript);
  window.eval(reviewScript);
  await window.HelpApp.mountAtom();
  const main = await waitFor(
    () => {
      const node = window.document.getElementById("main");
      if (node && /durable comparison snapshot|After atom is unavailable|Review request failed/i.test(node.textContent)) {
        return node;
      }
      return null;
    },
    "Missing After did not fail loudly in the main pane"
  );
  assert.doesNotMatch(main.textContent, /Loading review topic/);
  assert.ok(window.document.querySelector("[data-review-show-changes]"));
  dom.window.close();
});

test("Review Mode off does not fetch or render private new-content metadata", async () => {
  const mounted = await mountReviewHierarchy(
    "http://127.0.0.1:8767/index.html?review=1",
    '<main id="main"><div id="hubs"></div></main>',
    false
  );
  assert.equal(mounted.calls.includes("dashboard"), false);
  assert.equal(mounted.calls.includes("comparison"), false);
  assert.equal(mounted.window.document.querySelector(".review-new-content"), null);
  assert.equal(
    mounted.window.document.querySelector(".review-toggle button").textContent,
    "Review Mode off"
  );
  assert.equal(
    mounted.window.document.querySelector(".review-toggle button").getAttribute("aria-pressed"),
    "false"
  );
  mounted.dom.window.close();
});

test("Review Mode defaults to off when preference is unset", async () => {
  const dom = new JSDOM(
    '<!doctype html><html><body><main id="main"><div id="hubs"></div></main></body></html>',
    {
      url: "http://127.0.0.1:8767/index.html?review=1",
      pretendToBeVisual: true,
      runScripts: "outside-only",
    }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  const calls = [];
  window.fetch = async (requestUrl) => {
    const action = new URL(requestUrl, window.location.href).searchParams.get("action");
    calls.push(action);
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    return response({ error: "Unexpected action " + action }, false);
  };
  assert.equal(window.sessionStorage.getItem("helpReviewEnabled"), null);
  window.eval(reviewScript);
  window.document.dispatchEvent(
    new window.CustomEvent("help:mounted", {
      detail: {
        pack: { version: "test", hubs: [], diagrams: [], atoms: [] },
      },
    })
  );
  const button = await waitFor(
    () => window.document.querySelector(".review-toggle button"),
    "Review Mode toggle did not render"
  );
  await new Promise((resolve) => setTimeout(resolve, 10));
  assert.equal(button.textContent, "Review Mode off");
  assert.equal(button.getAttribute("aria-pressed"), "false");
  assert.equal(window.document.documentElement.classList.contains("review-mode"), false);
  assert.equal(calls.includes("dashboard"), false);
  assert.equal(window.sessionStorage.getItem("helpReviewEnabled"), null);
  window.close();
});

test("Review Mode preserves an explicit on preference", async () => {
  const mounted = await mountReviewHierarchy(
    "http://127.0.0.1:8767/index.html?review=1",
    '<main id="main"><div id="hubs"></div></main>',
    true
  );
  const button = mounted.window.document.querySelector(".review-toggle button");
  assert.equal(button.textContent, "Review Mode on");
  assert.equal(button.getAttribute("aria-pressed"), "true");
  assert.equal(mounted.window.document.documentElement.classList.contains("review-mode"), true);
  assert.equal(mounted.calls.includes("dashboard"), true);
  assert.equal(mounted.window.sessionStorage.getItem("helpReviewEnabled"), "true");
  mounted.dom.window.close();
});

test("compare deep link enables Review Mode when preference is unset", async () => {
  const mounted = await mountComparison(fixtures.existingAtom);
  assert.equal(mounted.window.sessionStorage.getItem("helpReviewEnabled"), "true");
  assert.equal(
    mounted.window.document.querySelector(".review-toggle button").textContent,
    "Review Mode on"
  );
  assert.ok(mounted.overlay);
  assert.equal(mounted.overlay.dataset.mode, "updated-only");
  mounted.dom.window.close();
});

test("issue deep link re-enables Review Mode and hydrates After even when preference was off", async () => {
  const fixture = fixtures.newAtom;
  const url = "http://127.0.0.1:8767/atom.html?id=navigating-the-app&review=1&issue=16";
  const dom = new JSDOM(
    "<!doctype html><html><body><main id=\"main\"></main></body></html>",
    { url, pretendToBeVisual: true, runScripts: "outside-only" }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  window.sessionStorage.setItem("helpReviewEnabled", "false");
  const pack = {
    version: "test",
    hubs: [{ id: "getting-oriented", title: "Getting oriented", atomIds: [] }],
    diagrams: [],
    atoms: [],
  };
  const calls = [];
  window.fetch = async (requestUrl) => {
    const request = new URL(requestUrl, window.location.href);
    if (!request.pathname.includes("/api/help-review")) {
      if (request.pathname.endsWith("latest.json")) {
        return response({ version: "test", url: "pack.json" });
      }
      return response(pack);
    }
    const action = request.searchParams.get("action");
    calls.push(action);
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "item") return response({ threads: [], baseline: null });
    if (action === "dashboard") return response(newAtomDashboard());
    if (action === "after-atom") return response(afterAtomResponse(fixture));
    if (action === "comparison") return response(comparisonResponse(fixture));
    if (action === "atom-actions") return response(emptyAtomActions(fixture.atomId));
    return response({ error: "Unexpected action " + action }, false);
  };
  window.eval(appScript);
  window.eval(reviewScript);
  await window.HelpApp.mountAtom();
  const main = await waitFor(
    () => {
      const node = window.document.getElementById("main");
      if (node && /Use the tab bar to move around the app/.test(node.textContent)) {
        return node;
      }
      return null;
    },
    "issue= deep link did not hydrate After when preference was previously off"
  );
  assert.equal(window.sessionStorage.getItem("helpReviewEnabled"), "true");
  assert.equal(
    window.document.querySelector(".review-toggle button").textContent,
    "Review Mode on"
  );
  assert.doesNotMatch(main.textContent, /Loading review topic/);
  assert.doesNotMatch(main.textContent, /Not present in your reviewed version/);
  assert.ok(calls.includes("after-atom"));
  dom.window.close();
});

test("review item links land on the atom without opening comparison", async () => {
  const fixture = fixtures.newAtom;
  const url = "http://127.0.0.1:8767/atom.html?id=navigating-the-app&review=1&compare=1&issue=16";
  const dom = new JSDOM(
    '<!doctype html><html><body><main id="main"><p data-help-block-id="b-1">Atom body</p></main></body></html>',
    { url, pretendToBeVisual: true, runScripts: "outside-only" }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  const calls = [];
  window.fetch = async (requestUrl) => {
    const action = new URL(requestUrl, window.location.href).searchParams.get("action");
    calls.push(action);
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "item") return response({ threads: [], baseline: null });
    if (action === "dashboard") return response(newAtomDashboard());
    if (action === "comparison") return response(comparisonResponse(fixture));
    if (action === "atom-actions") return response(emptyAtomActions(fixture.atomId));
    return response({ error: "Unexpected action " + action }, false);
  };
  window.eval(reviewScript);
  window.document.dispatchEvent(
    new window.CustomEvent("help:mounted", {
      detail: {
        pack: {
          version: "test",
          hubs: [],
          diagrams: [],
          atoms: [{
            id: "navigating-the-app",
            title: "Navigating the app",
            contentHash: "a".repeat(64),
            blocks: [],
          }],
        },
      },
    })
  );
  const showChanges = await waitFor(
    () => window.document.querySelector("[data-review-show-changes]"),
    "Show changes did not render"
  );
  await waitFor(() => calls.includes("dashboard"), "Dashboard did not load");
  assert.equal(window.document.querySelector(".review-comparison"), null);
  assert.equal(calls.includes("comparison"), false);
  assert.equal(new URL(window.location.href).searchParams.get("compare"), null);
  assert.equal(
    window.document.querySelector(".review-toggle button").textContent,
    "Review Mode on"
  );
  showChanges.click();
  const overlay = await waitFor(
    () => window.document.querySelector(".review-comparison"),
    "Show changes did not open comparison"
  );
  assert.equal(overlay.dataset.mode, "updated-only");
  assert.equal(calls.includes("comparison"), true);
  window.close();
});

test("review action controls expose title and aria-description hints", async () => {
  const mounted = await mountComparison(fixtures.existingAtom);
  const { window, overlay } = mounted;
  const doc = window.document;

  function assertHint(node, expected) {
    assert.ok(node, "missing control for hint: " + expected);
    assert.equal(node.getAttribute("title"), expected);
    assert.equal(node.getAttribute("aria-description"), expected);
  }

  assertHint(
    doc.querySelector(".review-toggle button"),
    "Turn Review Mode off and hide review tools. Your reading view stays."
  );
  assertHint(
    doc.querySelector(".review-atom-actions .review-primary"),
    "Open a review session on this topic. Does not change other topics."
  );
  const buildButton = doc.querySelector("[data-review-build]");
  assert.ok(buildButton);
  assert.equal(buildButton.disabled, true);
  assert.equal(
    buildButton.getAttribute("aria-description"),
    "Handle open Fix this comments on this topic: draft a Help PR + preview so you can Show changes. Does not publish live. Usually ~10–15 minutes — refresh when Ready appears."
  );
  assert.equal(
    buildButton.getAttribute("title"),
    "No open Fix this threads awaiting the agent on this topic."
  );
  assert.equal(
    doc.querySelector("[data-review-publish]"),
    null,
    "Publish moves to home — not atom chrome"
  );
  assertHint(
    Array.from(doc.querySelectorAll(".review-atom-actions .review-button"))
      .find((button) => button.textContent === "Browse all"),
    "List every review conversation on this topic. Secondary — prefer the marked text."
  );
  assertHint(
    doc.querySelector("[data-review-show-changes]"),
    "Open a comparison of the published topic against the proposed update."
  );

  assertHint(
    modeButton(overlay, "updated-only"),
    "Show only the updated version, like normal reading."
  );
  assertHint(
    modeButton(overlay, "side-by-side"),
    "Show the published and updated versions next to each other."
  );
  assertHint(
    modeButton(overlay, "inline"),
    "Show published and updated text mixed together with changes marked."
  );
  assertHint(
    overlay.querySelector(".review-highlight-toggle input"),
    "Turn change markings on or off in the Updated-only view."
  );
  assertHint(
    overlay.querySelector('[data-change-navigation="previous"]'),
    "Jump to the previous changed block in this comparison."
  );
  assertHint(
    overlay.querySelector('[data-change-navigation="next"]'),
    "Jump to the next changed block in this comparison."
  );
  assertHint(
    Array.from(overlay.querySelectorAll(".review-comparison-controls .review-button"))
      .find((button) => button.textContent === "Return to atom"),
    "Close the comparison and go back to the normal topic view."
  );

  const resolve = Array.from(overlay.querySelectorAll(".review-comparison-conversation .review-button"))
    .find((button) => button.textContent === "Resolve thread");
  assertHint(
    resolve,
    "Accept this Ready fix. Removes the on-page mark and attention badge. Publishing the Help change stays a separate step."
  );
  const deleteReady = Array.from(overlay.querySelectorAll(".review-comparison-conversation .review-button"))
    .find((button) => button.textContent === "Delete");
  assertHint(
    deleteReady,
    "Delete this conversation. Removes the on-page mark and attention badge. GitHub keeps the history."
  );

  modeButton(overlay, "side-by-side").click();
  assertHint(
    overlay.querySelector(".review-sync-toggle input"),
    "Keep both panes scrolling together in side-by-side view."
  );

  window.close();
});

test("comparison fails loud when the After atom is unavailable", async () => {
  const mounted = await mountComparison(fixtures.existingAtom, { after: null });
  const alert = await waitFor(
    () => mounted.window.document.querySelector('[role="alert"]'),
    "Missing After error was not shown"
  );
  assert.match(alert.textContent, /After atom is unavailable/);
  assert.equal(mounted.window.document.querySelector(".review-comparison"), null);
  mounted.dom.window.close();
});

async function mountAtomReview(options = {}) {
  const atom = options.atom || {
    id: "viewfinder-chip",
    title: "Viewfinder chip",
    summary: "After summary.",
    hubs: ["getting-oriented"],
    bodyHtml:
      "<p data-help-block-id=\"b-change000001\" data-help-content-hash=\"new\">" +
      "The chip shows every active Click.</p>" +
      "<p data-help-block-id=\"b-kept00000001\" data-help-content-hash=\"same\">" +
      "Keep this block.</p>",
    contentHash: "after",
    blocks: [
      { id: "b-change000001", contentHash: "new", snapshot: "The chip shows every active Click." },
      { id: "b-kept00000001", contentHash: "same", snapshot: "Keep this block." },
    ],
  };
  const threads = options.threads || [];
  let createdThread = null;
  let buildCancelled = false;
  const requests = [];
  const url = "http://127.0.0.1:8767/atom.html?id=" + encodeURIComponent(atom.id) + "&review=1";
  const dom = new JSDOM(
    "<!doctype html><html><head><style>" + reviewCss + "</style></head>" +
      "<body><main id=\"main\"></main></body></html>",
    { url, pretendToBeVisual: true, runScripts: "outside-only" }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  window.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
  window.HTMLDialogElement.prototype.close = function () {
    this.open = false;
    this.dispatchEvent(new window.Event("close"));
  };
  window.sessionStorage.setItem("helpReviewEnabled", "true");
  const pack = Object.assign(
    {
      version: "test",
      hubs: [{ id: "getting-oriented", title: "Getting oriented", atomIds: [atom.id] }],
      diagrams: [],
      atoms: [atom],
    },
    options.packExtras || {},
    { atoms: [atom] }
  );
  window.fetch = async (requestUrl, init = {}) => {
    const request = new URL(requestUrl, window.location.href);
    if (!request.pathname.includes("/api/help-review")) {
      if (request.pathname.endsWith("latest.json")) {
        return response({ version: "test", url: "pack.json" });
      }
      return response(pack);
    }
    const action = request.searchParams.get("action");
    requests.push({
      action,
      method: init.method || "GET",
      body: init.body ? JSON.parse(init.body) : null,
    });
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "item") {
      // Simulate GitHub list lag after create: omit the new thread until a
      // later reconcile (or never, when lagForever is set).
      if (options.lagItemAfterCreate && createdThread) {
        return response({ threads: threads.slice(), baseline: null });
      }
      const live = createdThread ? threads.concat([createdThread]) : threads;
      return response({ threads: live, baseline: null });
    }
    if (action === "dashboard") {
      const baselines = Object.assign({}, options.baselines || {});
      if (buildCancelled && baselines[atom.id]) {
        baselines[atom.id] = Object.assign({}, baselines[atom.id], {
          status: "in-review",
          turn: "your-turn",
        });
      }
      if (options.lagItemAfterCreate && createdThread) {
        return response({
          baselines: baselines,
          threads: threads.map((thread) => ({
            number: thread.number,
            state: thread.state,
            awaitingCarl: thread.awaitingCarl,
            awaitingAgent: thread.awaitingAgent,
            annotation: thread.annotation,
          })),
        });
      }
      const live = createdThread ? threads.concat([createdThread]) : threads;
      return response({
        baselines: baselines,
        threads: live.map((thread) => ({
          number: thread.number,
          state: thread.state,
          awaitingCarl: thread.awaitingCarl,
          awaitingAgent: thread.awaitingAgent,
          annotation: thread.annotation,
        })),
      });
    }
    if (action === "create-thread" && init.method === "POST") {
      const body = JSON.parse(init.body);
      createdThread = {
        number: 77,
        state: "open",
        stateLabel: "Awaiting agent",
        awaitingAgent: true,
        awaitingCarl: false,
        url: "https://github.com/carlheinmostert/myclick-help/issues/77",
        createdAt: "2026-07-11T09:00:00Z",
        author: { login: "reviewer", association: "owner" },
        annotation: {
          atomId: atom.id,
          blockId: body.blockId,
          type: body.type,
          quote: body.quote,
          comment: body.comment,
          originalSnapshot: body.originalSnapshot,
          prefix: body.prefix || "",
          suffix: body.suffix || "",
        },
        comments: [],
      };
      return {
        ok: true,
        status: 201,
        async json() {
          return { number: 77, url: createdThread.url, thread: createdThread };
        },
      };
    }
    if (action === "replace-text" && init.method === "POST") {
      const body = JSON.parse(init.body);
      if (options.replaceError) {
        return response({ error: options.replaceError }, false);
      }
      const closed = {
        number: 88,
        state: "closed",
        stateLabel: "Resolved",
        awaitingAgent: false,
        awaitingCarl: false,
        url: "https://github.com/carlheinmostert/myclick-help/issues/88",
        createdAt: "2026-07-11T09:05:00Z",
        author: { login: "reviewer", association: "owner" },
        annotation: {
          atomId: atom.id,
          blockId: body.blockId,
          type: "replace-this",
          quote: body.quote,
          replacement: body.replacement,
          comment: body.comment || "Replaced in place.",
          originalSnapshot: body.originalSnapshot,
          prefix: body.prefix || "",
          suffix: body.suffix || "",
        },
        comments: [],
      };
      return {
        ok: true,
        status: 201,
        async json() {
          return {
            number: 88,
            url: closed.url,
            thread: closed,
            appliedLocally: true,
            packVersion: "test-replaced",
            block: {
              id: body.blockId,
              contentHash: "replaced-hash",
            },
            atom: {
              id: atom.id,
              contentHash: "atom-replaced",
              bodyHtml: atom.bodyHtml,
              blocks: (atom.blocks || []).map((entry) =>
                entry.id === body.blockId
                  ? { ...entry, contentHash: "replaced-hash" }
                  : entry
              ),
            },
          };
        },
      };
    }
    if (action === "close-thread" && init.method === "POST") {
      if (options.closeError) {
        return response({ error: options.closeError }, false);
      }
      const body = JSON.parse(init.body);
      const target = threads.find((thread) => thread.number === body.issueNumber) ||
        (createdThread && createdThread.number === body.issueNumber ? createdThread : null);
      if (target) {
        target.state = "closed";
        target.stateLabel = "Resolved";
        target.awaitingCarl = false;
        target.awaitingAgent = false;
      }
      return response({ ok: true });
    }
    if (action === "atom-actions") {
      if (buildCancelled) {
        const cancelledActions = emptyAtomActions(atom.id);
        cancelledActions.actions.build.enabled = true;
        cancelledActions.actions.build.reason = null;
        cancelledActions.actions.build.cancelEnabled = false;
        return response(cancelledActions);
      }
      return response(options.atomActions || emptyAtomActions(atom.id));
    }
    if (action === "cancel-build" && init.method === "POST") {
      buildCancelled = true;
      const cancelledActions = emptyAtomActions(atom.id);
      cancelledActions.actions.build.enabled = true;
      cancelledActions.actions.build.reason = null;
      cancelledActions.actions.build.cancelEnabled = false;
      return response({
        cancelled: [{ id: "build-test", status: "cancelled" }],
        lifecycle: {
          status: "in-review",
          turn: "your-turn",
          atomId: atom.id,
        },
        actions: cancelledActions.actions,
      });
    }
    return response({ error: "Unexpected action " + action }, false);
  };
  window.eval(appScript);
  window.eval(reviewScript);
  await window.HelpApp.mountAtom();
  await waitFor(
    () => window.document.documentElement.classList.contains("review-mode") &&
      window.document.querySelector("[data-help-block-id]"),
    "Review Mode atom did not activate"
  );
  await waitFor(
    () => requests.some((entry) => entry.action === "item"),
    "Review item fetch did not run"
  );
  return { window, dom, requests, getCreated: () => createdThread };
}

test("Cancel Build appears while Waiting for agent and returns Your turn", async () => {
  const queuedActions = emptyAtomActions("viewfinder-chip");
  queuedActions.actions.build.enabled = false;
  queuedActions.actions.build.reason = "A Build for this topic is already queued.";
  queuedActions.actions.build.status = "queued";
  queuedActions.actions.build.statusLabel = "Queued for agent";
  queuedActions.actions.build.cancelEnabled = true;
  queuedActions.actions.build.requestId = "build-test";
  queuedActions.actions.build.issueNumbers = [41];

  const mounted = await mountAtomReview({
    baselines: {
      "viewfinder-chip": {
        atomId: "viewfinder-chip",
        status: "in-review",
        turn: "waiting-for-agent",
        contentHash: "after",
      },
    },
    atomActions: queuedActions,
    threads: [{
      number: 41,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/41",
      createdAt: "2026-07-11T09:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-change000001",
        type: "fix-this",
        quote: "every active Click",
        comment: "Make this clearer.",
        originalSnapshot: "The chip shows every active Click.",
      },
      comments: [],
    }],
  });
  const cancel = await waitFor(
    () => mounted.window.document.querySelector("[data-review-cancel-build]"),
    "Cancel Build did not render while Waiting for agent"
  );
  assert.equal(cancel.textContent, "Cancel Build");
  assert.equal(
    cancel.getAttribute("title"),
    "Cancel the queued or in-progress Build for this topic and take the turn back. Open Fix this threads stay In review."
  );
  assert.ok(
    mounted.window.document.querySelector('.review-eye-status[data-phase="waiting-agent"]') ||
      mounted.window.document.querySelector('.review-atom-status[data-phase="waiting-agent"]'),
    "Atom chrome should show Waiting for agent before Cancel Build"
  );
  cancel.click();
  await waitFor(
    () => mounted.requests.some((entry) => entry.action === "cancel-build"),
    "cancel-build API was not called"
  );
  const cancelCall = mounted.requests.find((entry) => entry.action === "cancel-build");
  assert.equal(cancelCall.method, "POST");
  assert.equal(cancelCall.body.atomId, "viewfinder-chip");
  await waitFor(
    () => !mounted.window.document.querySelector("[data-review-cancel-build]"),
    "Cancel Build should hide after returning to Your turn"
  );
  await waitFor(
    () => {
      const toast = mounted.window.document.querySelector(".review-toast, [role='status']");
      return toast && /Build cancelled — your turn/i.test(toast.textContent);
    },
    "Cancel Build toast did not appear"
  );
  mounted.dom.window.close();
});

test("open awaiting-agent comments get in-context marks with scoped Open thread", async () => {
  const mounted = await mountAtomReview({
    threads: [{
      number: 41,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/41",
      createdAt: "2026-07-11T09:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-change000001",
        type: "fix-this",
        quote: "every active Click",
        comment: "Make this clearer.",
        originalSnapshot: "The chip shows every active Click.",
        prefix: "The chip shows ",
        suffix: ".",
      },
      comments: [],
    }, {
      number: 42,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/42",
      createdAt: "2026-07-11T09:05:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-kept00000001",
        type: "discuss-this",
        quote: "Keep this block",
        comment: "Do we still need this?",
        originalSnapshot: "Keep this block.",
        prefix: "",
        suffix: ".",
      },
      comments: [],
    }],
  });
  const { window } = mounted;
  const marks = await waitFor(
    () => {
      const nodes = window.document.querySelectorAll("mark.review-quote-highlight");
      return nodes.length >= 2 ? nodes : null;
    },
    "In-context review marks did not render for open comments"
  );
  assert.equal(marks.length, 2);
  assert.ok(window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'));
  assert.ok(window.document.querySelector('mark.review-quote-highlight[data-issue="42"]'));
  assert.equal(
    window.document.querySelectorAll(".review-anchor-marker").length,
    0,
    "#N pins must stay off — marks carry the affordance"
  );

  const mark41 = window.document.querySelector('mark.review-quote-highlight[data-issue="41"]');
  mark41.dispatchEvent(new window.MouseEvent("mouseenter", { bubbles: true }));
  const preview = await waitFor(
    () => {
      const card = window.document.querySelector(".review-comment-preview");
      return card && !card.hidden ? card : null;
    },
    "Hover preview did not appear on marked text"
  );
  assert.match(preview.textContent, /Make this clearer/);
  assert.match(preview.textContent, /Fix this/);
  assert.match(preview.textContent, /#41/);

  // Click the mark itself — primary path opens the scoped drawer (no hover → Open thread).
  mark41.click();
  const drawer = await waitFor(
    () => {
      const panel = window.document.querySelector(".review-drawer.is-open");
      if (!panel) return null;
      const card = panel.querySelector('[data-issue="41"]');
      return card ? panel : null;
    },
    "Clicking the marked quote did not open the matching scoped drawer"
  );
  assert.match(drawer.textContent, /Make this clearer/);
  assert.match(drawer.textContent, /every active Click/);
  assert.ok(
    window.document.body.classList.contains("review-rail-open"),
    "Open drawer must reserve the review rail so atom text can reflow"
  );
  assert.equal(
    drawer.querySelectorAll(".review-thread").length,
    1,
    "Scoped drawer must show only the opened issue, not every thread"
  );
  assert.doesNotMatch(drawer.textContent, /Do we still need this/);

  // Discuss marks use the same click → scoped drawer path.
  const mark42 = window.document.querySelector('mark.review-quote-highlight[data-issue="42"]');
  mark42.click();
  const discussDrawer = await waitFor(
    () => {
      const panel = window.document.querySelector(".review-drawer.is-open");
      if (!panel) return null;
      const card = panel.querySelector('[data-issue="42"]');
      return card ? panel : null;
    },
    "Clicking a Discuss mark did not open its scoped drawer"
  );
  assert.match(discussDrawer.textContent, /Do we still need this/);
  assert.equal(discussDrawer.querySelectorAll(".review-thread").length, 1);
  assert.doesNotMatch(discussDrawer.textContent, /Make this clearer/);
  mounted.dom.window.close();
});

test("Browse all lists every thread; Create thread leaves a mark and closes composer with toast", async () => {
  const mounted = await mountAtomReview({ threads: [], lagItemAfterCreate: true });
  const { window } = mounted;
  const browse = await waitFor(
    () => {
      const buttons = Array.from(
        window.document.querySelectorAll(".review-atom-actions button")
      );
      return buttons.find((button) => /Browse all/.test(button.textContent)) || null;
    },
    "Browse all control did not render"
  );
  browse.click();
  const browseDrawer = await waitFor(
    () => window.document.querySelector(".review-drawer.is-open"),
    "Browse all did not open the drawer"
  );
  assert.match(browseDrawer.textContent, /No review conversations on this item/);

  const block = window.document.querySelector('[data-help-block-id="b-change000001"]');
  assert.ok(block);
  const text = block.firstChild;
  const range = window.document.createRange();
  range.setStart(text, 14);
  range.setEnd(text, 31);
  range.getBoundingClientRect = () => ({
    left: 40,
    bottom: 80,
    top: 60,
    right: 120,
    width: 80,
    height: 20,
  });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const toolbarButton = await waitFor(
    () => window.document.querySelector(".review-selection-toolbar button"),
    "Selection toolbar did not appear"
  );
  toolbarButton.click();
  const composer = await waitFor(
    () => window.document.querySelector(".review-composer"),
    "Gutter composer did not open"
  );
  assert.equal(composer.tagName, "ASIDE", "Composer must be a fixed right-gutter panel");
  assert.match(composer.textContent, /New comment/);
  assert.match(
    composer.querySelector(".review-composer-quote").textContent,
    /every active/
  );
  assert.equal(
    window.document.querySelector(".review-drawer.is-open"),
    null,
    "Composer and thread drawer must not share the right rail at once"
  );
  const style = window.getComputedStyle(composer);
  assert.equal(style.position, "fixed", "Composer must stay fixed in the viewport");
  // Gutter panel is right-docked — never a floating box that can scroll off with the selection.
  assert.ok(
    !composer.style.top && !composer.style.left,
    "Composer must not be positioned near the selection via inline top/left"
  );
  composer.querySelector("textarea").value = "Sticky marker should appear after create.";
  composer.querySelector("form").dispatchEvent(
    new window.Event("submit", { bubbles: true, cancelable: true })
  );
  await waitFor(
    () => window.document.querySelector(".review-composer") === null,
    "Composer did not close immediately on create"
  );
  await waitFor(
    () => mounted.requests.some((entry) => entry.action === "create-thread"),
    "Create thread request was not sent"
  );
  const mark = await waitFor(
    () => window.document.querySelector('mark.review-quote-highlight[data-issue="77"]'),
    "Sticky mark did not appear after Create thread"
  );
  assert.ok(mark);
  assert.equal(window.document.querySelectorAll(".review-anchor-marker").length, 0);
  assert.equal(
    window.document.querySelector(".review-drawer.is-open"),
    null,
    "Create thread must not open the side panel"
  );
  const toast = await waitFor(
    () => window.document.querySelector(".review-toast"),
    "Create toast did not appear"
  );
  assert.match(toast.textContent, /Comment created|Creating comment/);
  assert.equal(window.document.querySelector(".review-composer"), null);

  // Lagging list refetch must not wipe the optimistic mark (no full page reload).
  await waitFor(
    () => mounted.requests.filter((entry) => entry.action === "item").length >= 2,
    "Post-create item refresh did not run"
  );
  await new Promise((resolve) => setTimeout(resolve, 40));
  assert.ok(
    window.document.querySelector('mark.review-quote-highlight[data-issue="77"]'),
    "Optimistic mark must survive a lagging item list refresh"
  );
  assert.equal(
    window.document.querySelector("#review-changed-or-removed"),
    null,
    "Atom page must not show the Changed or removed dump bar"
  );
  assert.equal(
    window.document.querySelector(".review-change-nav"),
    null,
    "Atom page must not show Previous/Next attention strip"
  );
  mounted.dom.window.close();
});

test("Atom review chrome omits the Changed or removed dump bar", async () => {
  const mounted = await mountAtomReview({
    threads: [{
      number: 41,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/41",
      createdAt: "2026-07-11T09:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        // Anchor no longer on the page — classic orphan / changed-or-removed case.
        blockId: "b-gone000000001",
        type: "fix-this",
        quote: "text that left the atom",
        comment: "This quote is gone.",
        originalSnapshot: "text that left the atom",
        prefix: "",
        suffix: ".",
      },
      comments: [],
      commentsLoaded: true,
    }],
  });
  const { window } = mounted;
  await waitFor(
    () => mounted.requests.some((entry) => entry.action === "dashboard"),
    "Dashboard did not load"
  );
  await new Promise((resolve) => setTimeout(resolve, 40));
  assert.equal(window.document.querySelector("#review-changed-or-removed"), null);
  assert.equal(window.document.querySelector(".review-change-nav"), null);
  assert.equal(window.document.querySelectorAll("mark.review-quote-highlight").length, 0);
  const browse = Array.from(
    window.document.querySelectorAll(".review-atom-actions button")
  ).find((button) => /Browse all/.test(button.textContent));
  assert.ok(browse, "Browse all must remain as the quiet secondary path");
  browse.click();
  const drawer = await waitFor(
    () => window.document.querySelector(".review-drawer.is-open"),
    "Browse all did not open"
  );
  assert.match(drawer.textContent, /This quote is gone/);
  mounted.dom.window.close();
});

test("Delete removes an open thread from the scoped drawer", async () => {
  const mounted = await mountAtomReview({
    threads: [{
      number: 41,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/41",
      createdAt: "2026-07-11T09:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-change000001",
        type: "fix-this",
        quote: "every active Click",
        comment: "Accidental comment — ignore.",
        originalSnapshot: "The chip shows every active Click.",
        prefix: "The chip shows ",
        suffix: ".",
      },
      comments: [],
    }],
  });
  const { window } = mounted;
  const mark = await waitFor(
    () => window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "In-context mark did not render before delete"
  );
  mark.dispatchEvent(new window.MouseEvent("mouseenter", { bubbles: true }));
  const preview = await waitFor(
    () => {
      const card = window.document.querySelector(".review-comment-preview");
      return card && !card.hidden ? card : null;
    },
    "Hover preview did not appear"
  );
  assert.equal(
    Array.from(preview.querySelectorAll("button")).some((button) =>
      button.textContent === "Dismiss"
    ),
    false,
    "Preview must not show Dismiss — click away already hides it"
  );
  const previewDelete = Array.from(preview.querySelectorAll("button")).find(
    (button) => button.textContent === "Delete"
  );
  assert.ok(previewDelete, "Delete control missing from hover preview");
  assert.equal(
    previewDelete.getAttribute("title"),
    "Delete this conversation. Removes the on-page mark and attention badge. GitHub keeps the history."
  );
  preview.querySelector("button.review-primary").click();
  const drawer = await waitFor(
    () => window.document.querySelector('.review-drawer.is-open [data-issue="41"]'),
    "Scoped drawer did not open"
  );
  const del = Array.from(drawer.querySelectorAll("button")).find(
    (button) => button.textContent === "Delete"
  );
  assert.ok(del, "Delete control missing from scoped drawer");
  assert.equal(
    del.getAttribute("title"),
    "Delete this conversation. Removes the on-page mark and attention badge. GitHub keeps the history."
  );
  assert.equal(
    del.getAttribute("aria-description"),
    "Delete this conversation. Removes the on-page mark and attention badge. GitHub keeps the history."
  );
  del.click();
  await waitFor(
    () => mounted.requests.some((entry) =>
      entry.action === "close-thread" &&
      entry.method === "POST" &&
      entry.body &&
      entry.body.issueNumber === 41
    ),
    "close-thread was not posted"
  );
  await waitFor(
    () => !window.document.querySelector(".review-drawer.is-open"),
    "Scoped drawer stayed open after delete"
  );
  await waitFor(
    () => !window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "On-page mark remained after delete"
  );
  mounted.dom.window.close();
});

test("Delete from the hover preview closes the thread without opening the drawer", async () => {
  const mounted = await mountAtomReview({
    threads: [{
      number: 42,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/42",
      createdAt: "2026-07-11T09:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-change000001",
        type: "fix-this",
        quote: "every active Click",
        comment: "Accidental — delete from preview.",
        originalSnapshot: "The chip shows every active Click.",
        prefix: "The chip shows ",
        suffix: ".",
      },
      comments: [],
    }],
  });
  const { window } = mounted;
  const mark = await waitFor(
    () => window.document.querySelector('mark.review-quote-highlight[data-issue="42"]'),
    "In-context mark did not render before preview delete"
  );
  mark.dispatchEvent(new window.MouseEvent("mouseenter", { bubbles: true }));
  const preview = await waitFor(
    () => {
      const card = window.document.querySelector(".review-comment-preview");
      return card && !card.hidden ? card : null;
    },
    "Hover preview did not appear"
  );
  const del = Array.from(preview.querySelectorAll("button")).find(
    (button) => button.textContent === "Delete"
  );
  assert.ok(del, "Delete control missing from hover preview");
  del.click();
  await waitFor(
    () => mounted.requests.some((entry) =>
      entry.action === "close-thread" &&
      entry.method === "POST" &&
      entry.body &&
      entry.body.issueNumber === 42
    ),
    "close-thread was not posted from preview Delete"
  );
  await waitFor(
    () => !window.document.querySelector('mark.review-quote-highlight[data-issue="42"]'),
    "On-page mark remained after preview Delete"
  );
  assert.equal(
    window.document.querySelector(".review-drawer.is-open"),
    null,
    "Drawer must stay closed when deleting from the preview"
  );
  mounted.dom.window.close();
});

test("click outside the gutter composer dismisses it without closing a thread drawer pattern", async () => {
  const mounted = await mountAtomReview({ threads: [] });
  const { window } = mounted;
  const block = window.document.querySelector('[data-help-block-id="b-change000001"]');
  assert.ok(block);
  const text = block.firstChild;
  const range = window.document.createRange();
  range.setStart(text, 14);
  range.setEnd(text, 31);
  range.getBoundingClientRect = () => ({
    left: 40,
    bottom: 80,
    top: 60,
    right: 120,
    width: 80,
    height: 20,
  });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const toolbarButton = await waitFor(
    () => window.document.querySelector(".review-selection-toolbar button"),
    "Selection toolbar did not appear"
  );
  toolbarButton.click();
  const composer = await waitFor(
    () => window.document.querySelector(".review-composer"),
    "Gutter composer did not open"
  );
  composer.querySelector("textarea").value = "Keep typing…";
  composer.querySelector("textarea").dispatchEvent(
    new window.MouseEvent("pointerdown", { bubbles: true, capture: true })
  );
  assert.ok(
    window.document.querySelector(".review-composer"),
    "Pointer inside composer must not dismiss it"
  );
  // Quote pin is page content — clicking it must dismiss (capture-phase handler).
  const pin = window.document.querySelector(".review-composer-source");
  if (pin) {
    pin.dispatchEvent(new window.MouseEvent("pointerdown", { bubbles: true }));
    assert.equal(
      window.document.querySelector(".review-composer"),
      null,
      "Pointer on the quote pin must dismiss the composer"
    );
  } else {
    window.document.getElementById("main").dispatchEvent(
      new window.MouseEvent("pointerdown", { bubbles: true })
    );
    assert.equal(
      window.document.querySelector(".review-composer"),
      null,
      "Pointer outside composer must dismiss it"
    );
  }
  assert.equal(
    window.document.querySelector(".review-selection-toolbar") &&
      window.document.querySelector(".review-selection-toolbar").hidden,
    true,
    "Selection toolbar should hide when compose is cancelled"
  );
  mounted.dom.window.close();
});

test("quote marks span nested glossary nodes without boxing the paragraph", async () => {
  const mounted = await mountAtomReview({
    atom: {
      id: "viewfinder-chip",
      title: "Viewfinder chip",
      summary: "After summary.",
      hubs: ["getting-oriented"],
      bodyHtml:
        "<p data-help-block-id=\"b-change000001\" data-help-content-hash=\"new\">" +
        "The chip shows every active " +
        "<span class=\"glossary-term\" data-glossary-id=\"click\">Click</span>.</p>" +
        "<p data-help-block-id=\"b-kept00000001\" data-help-content-hash=\"same\">" +
        "Keep this block.</p>",
      contentHash: "after",
      blocks: [
        {
          id: "b-change000001",
          contentHash: "new",
          snapshot: "The chip shows every active Click.",
        },
        { id: "b-kept00000001", contentHash: "same", snapshot: "Keep this block." },
      ],
    },
    threads: [{
      number: 41,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/41",
      createdAt: "2026-07-11T09:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-change000001",
        type: "fix-this",
        quote: "every active Click",
        comment: "Highlight only the quote.",
        originalSnapshot: "The chip shows every active Click.",
        prefix: "The chip shows ",
        suffix: ".",
      },
      comments: [],
    }],
  });
  const { window } = mounted;
  const mark = await waitFor(
    () => window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "Cross-node quote mark did not render"
  );
  assert.match(mark.textContent, /every active\s*Click/);
  assert.equal(
    window.document.querySelectorAll(".review-media-has-comment").length,
    0,
    "Text comments must not outline the whole paragraph"
  );
  const block = window.document.querySelector('[data-help-block-id="b-change000001"]');
  assert.ok(block);
  assert.equal(block.classList.contains("review-media-has-comment"), false);
  mounted.dom.window.close();
});

test("Close API failure keeps the mark and shows an error", async () => {
  const mounted = await mountAtomReview({
    closeError: "GitHub refused to close the issue",
    threads: [{
      number: 41,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/41",
      createdAt: "2026-07-11T09:00:00Z",
      author: { login: "carlheinmostert", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-change000001",
        type: "fix-this",
        quote: "every active Click",
        comment: "Accidental comment — ignore.",
        originalSnapshot: "The chip shows every active Click.",
        prefix: "The chip shows ",
        suffix: ".",
      },
      comments: [],
    }],
  });
  const { window } = mounted;
  const mark = await waitFor(
    () => window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "In-context mark did not render before failed dismiss"
  );
  mark.dispatchEvent(new window.MouseEvent("mouseenter", { bubbles: true }));
  const preview = await waitFor(
    () => {
      const card = window.document.querySelector(".review-comment-preview");
      return card && !card.hidden ? card : null;
    },
    "Hover preview did not appear"
  );
  preview.querySelector("button.review-primary").click();
  const drawer = await waitFor(
    () => window.document.querySelector('.review-drawer.is-open [data-issue="41"]'),
    "Scoped drawer did not open"
  );
  const del = Array.from(drawer.querySelectorAll("button")).find(
    (button) => button.textContent === "Delete"
  );
  assert.ok(del);
  del.click();
  const alert = await waitFor(
    () => window.document.querySelector(".review-error"),
    "Delete failure did not surface an error"
  );
  assert.match(alert.textContent, /GitHub refused to close the issue/);
  assert.ok(
    window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "Mark must remain when close-thread fails"
  );
  assert.ok(
    window.document.querySelector(".review-drawer.is-open"),
    "Drawer should stay open after a failed delete"
  );
  mounted.dom.window.close();
});

test("quote marks paint from item summaries without waiting on dashboard or atom-actions", async () => {
  const atom = {
    id: "viewfinder-chip",
    title: "Viewfinder chip",
    summary: "After summary.",
    hubs: ["getting-oriented"],
    bodyHtml:
      "<p data-help-block-id=\"b-change000001\" data-help-content-hash=\"new\">" +
      "The chip shows every active Click.</p>",
    contentHash: "after",
    blocks: [
      { id: "b-change000001", contentHash: "new", snapshot: "The chip shows every active Click." },
    ],
  };
  const thread = {
    number: 41,
    state: "open",
    stateLabel: "Awaiting agent",
    awaitingAgent: true,
    awaitingCarl: false,
    commentsLoaded: false,
    url: "https://github.com/carlheinmostert/myclick-help/issues/41",
    createdAt: "2026-07-11T09:00:00Z",
    author: { login: "carlheinmostert", association: "owner" },
    annotation: {
      atomId: "viewfinder-chip",
      blockId: "b-change000001",
      type: "fix-this",
      quote: "every active Click",
      comment: "Accidental comment — ignore.",
      originalSnapshot: "The chip shows every active Click.",
      prefix: "The chip shows ",
      suffix: ".",
    },
    comments: [],
  };
  let releaseSlow;
  const slowGate = new Promise((resolve) => { releaseSlow = resolve; });
  const requests = [];
  const url = "http://127.0.0.1:8767/atom.html?id=viewfinder-chip&review=1";
  const pack = {
    version: "test",
    hubs: [{ id: "getting-oriented", title: "Getting oriented", atomIds: [atom.id] }],
    diagrams: [],
    atoms: [atom],
  };
  const dom = new JSDOM(
    "<!doctype html><html><head><style>" + reviewCss + "</style></head>" +
      "<body><main id=\"main\"></main></body></html>",
    { url, pretendToBeVisual: true, runScripts: "outside-only" }
  );
  const { window } = dom;
  window.HelpReviewCore = Core;
  window.CSS ||= {};
  window.CSS.escape ||= (value) => String(value).replace(/"/g, "\\\"");
  window.HTMLElement.prototype.scrollIntoView = function () {};
  window.sessionStorage.setItem("helpReviewEnabled", "true");
  window.fetch = async (requestUrl) => {
    const request = new URL(requestUrl, window.location.href);
    if (!request.pathname.includes("/api/help-review")) {
      if (request.pathname.endsWith("latest.json")) {
        return response({ version: "test", url: "pack.json" });
      }
      return response(pack);
    }
    const action = request.searchParams.get("action");
    requests.push(action);
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "item") {
      return response({ threads: [thread], baseline: null });
    }
    if (action === "dashboard" || action === "atom-actions") {
      await slowGate;
      if (action === "dashboard") {
        return response({ baselines: {}, threads: [] });
      }
      return response(emptyAtomActions(atom.id));
    }
    return response({ error: "Unexpected action " + action }, false);
  };
  window.eval(appScript);
  window.eval(reviewScript);
  await window.HelpApp.mountAtom();
  await waitFor(
    () => window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "Mark did not paint before slow dashboard/atom-actions resolved"
  );
  assert.ok(
    window.document.querySelector(".review-atom-actions"),
    "Review chrome should be visible while secondary fetches are still pending"
  );
  assert.ok(
    !requests.includes("thread"),
    "Mark hydration must not wait on per-thread comment fetches"
  );
  releaseSlow();
  await waitFor(
    () => requests.includes("dashboard") && requests.includes("atom-actions"),
    "Secondary review fetches never completed"
  );
  await waitFor(
    () => window.document.querySelector(".review-atom-actions"),
    "Secondary chrome did not finish rendering"
  );
  // Let the progressive refresh promise settle before tearing down the DOM.
  await new Promise((resolve) => setTimeout(resolve, 20));
  assert.ok(
    window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "Mark must remain after secondary chrome finishes"
  );
  dom.window.close();
});

test("selection toolbar offers Replace this and applies optimistic text", async () => {
  const mounted = await mountAtomReview({ threads: [] });
  const { window } = mounted;
  await waitFor(
    () => window.document.documentElement.classList.contains("review-mode"),
    "Review Mode did not enable"
  );
  const block = window.document.querySelector('[data-help-block-id="b-change000001"]');
  const text = block.firstChild;
  const full = text.textContent;
  const quoteStart = full.indexOf("every active Click");
  assert.ok(quoteStart >= 0, "fixture text must include the target quote");
  const range = window.document.createRange();
  range.setStart(text, quoteStart);
  range.setEnd(text, quoteStart + "every active Click".length);
  range.getBoundingClientRect = () => ({
    left: 40, bottom: 80, top: 60, right: 120, width: 80, height: 20,
  });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const toolbar = await waitFor(
    () => window.document.querySelector(".review-selection-toolbar"),
    "Selection toolbar did not appear"
  );
  assert.deepEqual(
    Array.from(toolbar.querySelectorAll("button")).map((button) => button.textContent),
    ["Fix this", "Discuss this", "Replace this"]
  );
  const replaceButton = Array.from(toolbar.querySelectorAll("button"))
    .find((button) => button.textContent === "Replace this");
  replaceButton.click();
  const composer = await waitFor(
    () => window.document.querySelector(".review-replace-composer"),
    "Replace composer did not open"
  );
  assert.match(composer.textContent, /Replace this/);
  assert.equal(
    composer.querySelector(".review-replace-original").textContent.trim(),
    "every active Click"
  );
  const textarea = composer.querySelector("textarea");
  textarea.value = "every trusted Click";
  composer.querySelector("form").dispatchEvent(
    new window.Event("submit", { bubbles: true, cancelable: true })
  );
  await waitFor(
    () => mounted.requests.some((entry) => entry.action === "replace-text"),
    "replace-text was not posted"
  );
  assert.match(block.textContent, /every trusted Click/);
  assert.doesNotMatch(block.textContent, /every active Click/);
  const request = mounted.requests.find((entry) => entry.action === "replace-text");
  assert.equal(request.body.type, "replace-this");
  assert.equal(request.body.replacement, "every trusted Click");
  assert.equal(request.body.quote, "every active Click");
  await waitFor(
    () => window.document.querySelector(".review-replace-composer") === null,
    "Replace composer did not close after success"
  );
  assert.equal(block.dataset.helpContentHash, "replaced-hash");
  const toast = await waitFor(
    () => window.document.querySelector(".review-toast"),
    "Replace toast did not appear"
  );
  assert.match(toast.textContent, /Replaced/);
  mounted.dom.window.close();
});

test("Replace this fails loud when the quote is gone and does not post", async () => {
  const mounted = await mountAtomReview({ threads: [] });
  const { window } = mounted;
  await waitFor(
    () => window.document.documentElement.classList.contains("review-mode"),
    "Review Mode did not enable"
  );
  const block = window.document.querySelector('[data-help-block-id="b-change000001"]');
  const text = block.firstChild;
  const range = window.document.createRange();
  range.setStart(text, 0);
  range.setEnd(text, 8);
  range.getBoundingClientRect = () => ({
    left: 40, bottom: 80, top: 60, right: 120, width: 80, height: 20,
  });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const replaceButton = await waitFor(
    () => Array.from(window.document.querySelectorAll(".review-selection-toolbar button"))
      .find((button) => button.textContent === "Replace this"),
    "Replace this button missing"
  );
  replaceButton.click();
  const composer = await waitFor(
    () => window.document.querySelector(".review-replace-composer"),
    "Replace composer did not open"
  );
  // Drift the DOM so the anchored quote no longer exists before submit.
  block.textContent = "Completely different wording.";
  composer.querySelector("textarea").value = "new wording";
  composer.querySelector("form").dispatchEvent(
    new window.Event("submit", { bubbles: true, cancelable: true })
  );
  await new Promise((resolve) => setTimeout(resolve, 30));
  assert.equal(
    mounted.requests.some((entry) => entry.action === "replace-text"),
    false,
    "Failed anchored replace must not call the API"
  );
  assert.match(
    window.document.body.textContent,
    /not found|drifted|required/i
  );
  mounted.dom.window.close();
});

test("thread drawer body scrolls so footer actions stay reachable", async () => {
  const longComment = "Line of conversation.\n".repeat(40);
  const mounted = await mountAtomReview({
    threads: [{
      number: 41,
      state: "open",
      stateLabel: "Awaiting agent",
      awaitingAgent: true,
      awaitingCarl: false,
      url: "https://github.com/carlheinmostert/myclick-help/issues/41",
      createdAt: "2026-07-11T08:00:00Z",
      author: { login: "reviewer", association: "owner" },
      annotation: {
        atomId: "viewfinder-chip",
        blockId: "b-change000001",
        type: "fix-this",
        quote: "every active Click",
        comment: longComment,
        originalSnapshot: "The chip shows every active Click.",
      },
      comments: [
        {
          id: 1,
          body: longComment,
          createdAt: "2026-07-11T08:10:00Z",
          author: { login: "agent", association: "member" },
        },
      ],
      commentsLoaded: true,
    }],
  });
  const { window } = mounted;
  const mark = await waitFor(
    () => window.document.querySelector('mark.review-quote-highlight[data-issue="41"]'),
    "Mark did not appear"
  );
  mark.click();
  const drawer = await waitFor(
    () => window.document.querySelector(".review-drawer.is-open"),
    "Drawer did not open"
  );
  const body = drawer.querySelector(".review-drawer-body");
  const style = window.getComputedStyle(body);
  assert.equal(style.overflowY, "auto");
  assert.match(drawer.textContent, /Delete/);
  assert.match(drawer.textContent, /View on GitHub/);
  const drawerStyle = window.getComputedStyle(drawer);
  assert.equal(drawerStyle.overflow, "hidden");
  assert.equal(style.overflowY, "auto");
  assert.ok(
    body.scrollHeight >= body.clientHeight,
    "Drawer body must be the scroll container for long threads"
  );
  mounted.dom.window.close();
});

test("atom page diagram figcaption selection opens Fix/Discuss/Replace toolbar", async () => {
  const atom = {
    id: "what-is-a-click",
    title: "What is a Click?",
    summary: "A private circle.",
    hubs: ["getting-oriented"],
    diagram: "what-is-a-click",
    bodyHtml:
      '<p data-help-block-id="b-c8445f46737a" data-help-content-hash="x">' +
      "A Click is the universal grouping primitive.</p>",
    contentHash: "ec94",
    blocks: [{ id: "b-c8445f46737a", contentHash: "x" }],
  };
  const diagram = {
    id: "what-is-a-click",
    alt: "A Click groups people, an optional premises map, and a recognition roster of faces kept clear.",
    reviewBlockId: "b-36d70cc0e2c8",
    contentHash: "95afc7877f7f7da9c894e4c4cde330042c3983df924d20cb80f8c8ead0b7ed50",
    svg:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">' +
      "<title>What is a Click?</title>" +
      '<text x="1" y="5">Click</text>' +
      '<text x="1" y="8">(optional map)</text>' +
      "</svg>",
    hotspots: [],
  };
  const mounted = await mountAtomReview({
    threads: [],
    atom,
    packExtras: { diagrams: [diagram] },
  });
  const { window } = mounted;
  await waitFor(
    () => window.document.documentElement.classList.contains("review-mode"),
    "Review Mode did not enable"
  );
  const figure = window.document.querySelector(
    '[data-help-media-identity="diagram:what-is-a-click"]'
  );
  assert.ok(figure, "diagram figure host must render");
  assert.equal(figure.tagName, "FIGURE");
  assert.equal(figure.dataset.helpReviewControl, "1");
  const caption = figure.querySelector(".diagram-caption");
  assert.ok(caption, "HTML figcaption must render under the whiteboard");
  assert.equal(caption.tagName, "FIGCAPTION");
  assert.equal(
    caption.textContent.trim(),
    "A Click groups people, an optional premises map, and a recognition roster of faces kept clear."
  );
  assert.equal(
    figure.contains(caption),
    true,
    "caption must be inside the data-help-block-id host"
  );

  const captionText = caption.firstChild;
  const range = window.document.createRange();
  range.setStart(captionText, 0);
  range.setEnd(captionText, "A Click groups".length);
  range.getBoundingClientRect = () => ({
    left: 40, bottom: 120, top: 100, right: 200, width: 160, height: 20,
  });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const toolbar = await waitFor(
    () => {
      const node = window.document.querySelector(".review-selection-toolbar");
      return node && !node.hidden ? node : null;
    },
    "Caption selection did not open the toolbar"
  );
  assert.deepEqual(
    Array.from(toolbar.querySelectorAll("button")).map((button) => button.textContent),
    ["Fix this", "Discuss this", "Replace this"]
  );

  // mouseup backup path (Safari under-fires selectionchange)
  toolbar.hidden = true;
  window.document.dispatchEvent(new window.MouseEvent("mouseup", { bubbles: true }));
  assert.equal(toolbar.hidden, false, "mouseup must refresh the selection toolbar");

  // SVG whiteboard label (“picture caption” text) maps to the durable HTML caption.
  selection.removeAllRanges();
  toolbar.hidden = true;
  const svgLabel = figure.querySelector("svg text");
  assert.ok(svgLabel, "whiteboard must include selectable SVG text");
  const svgTextNode = svgLabel.firstChild;
  assert.ok(svgTextNode, "SVG text label must have a text node");
  const svgRange = window.document.createRange();
  svgRange.setStart(svgTextNode, 0);
  svgRange.setEnd(svgTextNode, Math.min(4, svgTextNode.length || 4));
  try {
    svgRange.getBoundingClientRect = () => ({
      left: 80, bottom: 220, top: 200, right: 140, width: 60, height: 20,
    });
  } catch (_error) {
    // jsdom ranges may be sealed; positioning is best-effort for the test.
  }
  selection.addRange(svgRange);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  let svgToolbar = window.document.querySelector(".review-selection-toolbar");
  if (!svgToolbar || svgToolbar.hidden) {
    svgLabel.dispatchEvent(
      new window.MouseEvent("mouseup", { bubbles: true, cancelable: true })
    );
  }
  svgToolbar = await waitFor(
    () => {
      const node = window.document.querySelector(".review-selection-toolbar");
      return node && !node.hidden ? node : null;
    },
    "SVG picture-label selection did not open the toolbar"
  );
  assert.deepEqual(
    Array.from(svgToolbar.querySelectorAll("button")).map((button) => button.textContent),
    ["Fix this", "Discuss this", "Replace this"]
  );

  mounted.dom.window.close();
});

test("caption toolbar click survives mouseup refresh without rebuilding buttons", async () => {
  const atom = {
    id: "navigating-the-app",
    title: "Navigating the app",
    summary: "Ring navigation.",
    hubs: ["getting-oriented"],
    diagram: "app-navigation-ring",
    bodyHtml:
      '<p data-help-block-id="b-body00000001" data-help-content-hash="x">' +
      "Stream, Camera, and Light Table form a ring.</p>",
    contentHash: "nav1",
    blocks: [{ id: "b-body00000001", contentHash: "x" }],
  };
  const diagram = {
    id: "app-navigation-ring",
    alt: "Stream, Camera, and Light Table form a ring. Camera is home.",
    reviewBlockId: "b-diagram000001",
    contentHash: "d".repeat(64),
    svg:
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">' +
      "<title>App navigation</title><text x=\"1\" y=\"5\">Camera</text></svg>",
    hotspots: [],
  };
  const mounted = await mountAtomReview({
    threads: [],
    atom,
    packExtras: { diagrams: [diagram] },
  });
  const { window } = mounted;
  await waitFor(
    () => window.document.documentElement.classList.contains("review-mode"),
    "Review Mode did not enable"
  );
  const caption = window.document.querySelector(".diagram-caption");
  assert.ok(caption, "diagram caption must render");
  const captionText = caption.firstChild;
  const range = window.document.createRange();
  range.setStart(captionText, 0);
  range.setEnd(captionText, "Stream, Camera".length);
  range.getBoundingClientRect = () => ({
    left: 40, bottom: 120, top: 100, right: 200, width: 160, height: 20,
  });
  const selection = window.getSelection();
  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const toolbar = await waitFor(
    () => {
      const node = window.document.querySelector(".review-selection-toolbar");
      return node && !node.hidden ? node : null;
    },
    "Caption selection did not open the toolbar"
  );
  const fixBefore = Array.from(toolbar.querySelectorAll("button"))
    .find((button) => button.textContent === "Fix this");
  assert.ok(fixBefore, "Fix this button missing");

  // Real browsers: pointerdown → mouseup refresh → click. Rebuilding the
  // toolbar on mouseup destroys the mousedown target and cancels click.
  fixBefore.dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true }));
  assert.equal(toolbar.dataset.interacting, "1");
  window.document.dispatchEvent(new window.MouseEvent("mouseup", { bubbles: true }));
  assert.equal(
    toolbar.contains(fixBefore),
    true,
    "mouseup must not replace toolbar buttons while interacting"
  );
  fixBefore.click();
  const composer = await waitFor(
    () => window.document.querySelector(".review-composer"),
    "Caption Fix this did not open the composer"
  );
  assert.equal(
    composer.querySelector("#review-composer-type").value,
    "fix-this"
  );

  composer.querySelector("button[type='button']").click();
  await waitFor(
    () => !window.document.querySelector(".review-composer"),
    "Composer did not dismiss"
  );

  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const discuss = Array.from(
    window.document.querySelectorAll(".review-selection-toolbar button")
  ).find((button) => button.textContent === "Discuss this");
  discuss.dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true }));
  window.document.dispatchEvent(new window.MouseEvent("mouseup", { bubbles: true }));
  discuss.click();
  const discussComposer = await waitFor(
    () => window.document.querySelector(".review-composer"),
    "Caption Discuss this did not open the composer"
  );
  assert.equal(
    discussComposer.querySelector("#review-composer-type").value,
    "discuss-this"
  );
  discussComposer.querySelector("button[type='button']").click();
  await waitFor(
    () => !window.document.querySelector(".review-composer"),
    "Discuss composer did not dismiss"
  );

  selection.removeAllRanges();
  selection.addRange(range);
  window.document.dispatchEvent(new window.Event("selectionchange"));
  const replace = Array.from(
    window.document.querySelectorAll(".review-selection-toolbar button")
  ).find((button) => button.textContent === "Replace this");
  replace.dispatchEvent(new window.PointerEvent("pointerdown", { bubbles: true }));
  window.document.dispatchEvent(new window.MouseEvent("mouseup", { bubbles: true }));
  replace.click();
  const replaceComposer = await waitFor(
    () => window.document.querySelector(".review-composer"),
    "Caption Replace this did not open the composer"
  );
  assert.match(replaceComposer.textContent, /Replace this/);

  mounted.dom.window.close();
});
