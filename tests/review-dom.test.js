"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");
const Core = require("../web/review-core");
const fixtures = require("./fixtures/review-comparisons.json");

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
      before: { source: "comment-created", atom: fixture.before },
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
  url.searchParams.set("compare", "1");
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
  let comparisonCalls = 0;
  window.fetch = async (requestUrl, init = {}) => {
    const request = new URL(requestUrl, window.location.href);
    const action = request.searchParams.get("action");
    if (action === "session") {
      return response({
        authenticated: true,
        csrf: "test",
        user: { login: "reviewer", association: "owner" },
      });
    }
    if (action === "comparison") {
      comparisonCalls += 1;
      return response(Object.hasOwn(options, "after")
        ? comparisonResponse(fixture, options.after)
        : comparisonResponse(fixture));
    }
    if (action === "item") {
      return response({ threads: [], baseline: null });
    }
    if (action === "dashboard") {
      return response({ threads: [], baselines: {} });
    }
    if (action === "reply-thread" && init.method === "POST") {
      return response({ ok: true });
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
  const before = overlay.querySelector(".review-comparison-before");
  const after = overlay.querySelector(".review-comparison-after");
  const inline = overlay.querySelector(".review-comparison-inline-host");
  const sync = overlay.querySelector(".review-sync-toggle input");

  assert.equal(window.getComputedStyle(before).display, "grid");
  assert.equal(window.getComputedStyle(after).display, "grid");
  assert.equal(modeButton(overlay, "side-by-side").getAttribute("aria-pressed"), "true");
  assert.equal(sync.disabled, false);

  modeButton(overlay, "inline").click();
  assert.equal(overlay.dataset.mode, "inline");
  assert.equal(window.getComputedStyle(panes).display, "none");
  assert.notEqual(window.getComputedStyle(inline).display, "none");
  assert.equal(modeButton(overlay, "inline").getAttribute("aria-pressed"), "true");
  assert.equal(modeButton(overlay, "side-by-side").getAttribute("aria-pressed"), "false");
  assert.equal(sync.disabled, true);
  assert.equal(overlay.querySelector(".review-sync-toggle").hidden, true);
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
  assert.ok(after.querySelector(".review-comparison-pin"));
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

test("new atom fixture renders empty Before and every inline block as Added", async () => {
  const mounted = await mountComparison(fixtures.newAtom, { compareMode: "inline" });
  const { overlay } = mounted;
  assert.equal(overlay.dataset.mode, "inline");
  const labels = Array.from(overlay.querySelectorAll(".review-inline-block[data-compare-index]"))
    .map((node) => node.getAttribute("aria-label"));
  assert.deepEqual(labels, ["Added block 1", "Added block 2"]);
  assert.match(overlay.querySelector(".review-comparison-inline-host").textContent, /Use the tab bar/);

  modeButton(overlay, "updated-only").click();
  const after = overlay.querySelector(".review-comparison-after");
  assert.match(after.textContent, /Move around myClick/);
  assert.doesNotMatch(after.textContent, /Before summary/);
  mounted.dom.window.close();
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
