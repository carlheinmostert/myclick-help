"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const Core = require("../web/review-core");
const Store = require("../.help-review-server/review_store");

function block(id, text) {
  return {
    textContent: text,
    getAttribute(name) {
      return name === "data-help-block-id" ? id : null;
    },
  };
}

test("anchor resolves by stable id then quote context", () => {
  const direct = block("b-111111111111", "Keep this exact quote here.");
  assert.equal(
    Core.resolveAnchor(
      { blockId: "b-111111111111", quote: "exact quote" },
      [direct]
    ).strategy,
    "stable-id"
  );
  const moved = block("b-222222222222", "Prefix keep this exact quote here suffix.");
  assert.equal(
    Core.resolveAnchor(
      {
        blockId: "b-missing000000",
        quote: "exact quote",
        prefix: "Prefix keep this",
        suffix: "here suffix",
      },
      [moved]
    ).strategy,
    "quote-context"
  );
});

test("unresolved anchors remain orphaned", () => {
  assert.equal(
    Core.resolveAnchor(
      { blockId: "b-111111111111", quote: "deleted words" },
      [block("b-222222222222", "Different text")]
    ),
    null
  );
});

test("word diff labels insertions and deletions", () => {
  const diff = Core.diffWords("old clear words", "new clear words");
  assert.ok(diff.some((part) => part.type === "delete" && part.value === "old"));
  assert.ok(diff.some((part) => part.type === "insert" && part.value === "new"));
  assert.ok(diff.some((part) => part.type === "same" && part.value === "clear"));
});

test("changed blocks includes removed baseline blocks", () => {
  const value = Core.changedBlocks(
    [
      { id: "one", contentHash: "a" },
      { id: "gone", contentHash: "b" },
    ],
    [{ id: "one", contentHash: "c" }]
  );
  assert.deepEqual(value.changed.map((item) => item.id), ["one"]);
  assert.deepEqual(value.removed.map((item) => item.id), ["gone"]);
});

function reviewPack() {
  return {
    hubs: [
      { id: "start", atomIds: ["one", "two"] },
      { id: "school", atomIds: ["two"] },
    ],
    articles: [
      { id: "path-start", title: "Start path", atomIds: ["one", "two"] },
      { id: "path-school", title: "School path", atomIds: ["two"] },
    ],
    atoms: [
      {
        id: "one",
        hubs: ["start"],
        contentHash: "1".repeat(64),
        blocks: [
          { id: "b-111111111111", contentHash: "a".repeat(64) },
          { id: "b-222222222222", contentHash: "b".repeat(64) },
        ],
      },
      {
        id: "two",
        hubs: ["start", "school"],
        contentHash: "2".repeat(64),
        blocks: [{ id: "b-333333333333", contentHash: "c".repeat(64) }],
      },
      {
        id: "never-reviewed",
        hubs: ["start"],
        contentHash: "3".repeat(64),
        blocks: [{ id: "b-444444444444", contentHash: "d".repeat(64) }],
      },
    ],
  };
}

test("actionable hierarchy rolls unique leaves global to hub, atom and block", () => {
  const pack = reviewPack();
  const data = {
    baselines: {
      one: {
        contentHash: "0".repeat(64),
        blocks: [
          { id: "b-111111111111", contentHash: "0".repeat(64) },
          { id: "b-222222222222", contentHash: "b".repeat(64) },
        ],
      },
      two: {
        contentHash: "2".repeat(64),
        blocks: [{ id: "b-333333333333", contentHash: "c".repeat(64) }],
      },
    },
    threads: [
      {
        number: 7,
        state: "open",
        awaitingCarl: true,
        annotation: {
          atomId: "two",
          blockId: "b-333333333333",
          type: "discuss-this",
        },
      },
      {
        number: 8,
        state: "open",
        awaitingCarl: false,
        annotation: {
          atomId: "one",
          blockId: "b-222222222222",
          type: "discuss-this",
        },
      },
      {
        number: 9,
        state: "closed",
        awaitingCarl: true,
        annotation: {
          atomId: "one",
          blockId: "b-222222222222",
          type: "fix-this",
        },
      },
    ],
  };
  const rollup = Core.actionableHierarchy(pack, data);
  assert.equal(rollup.total, 2);
  assert.equal(rollup.hubs.start.count, 2);
  assert.equal(rollup.hubs.school.count, 1);
  assert.equal(rollup.articles["path-start"].count, 2);
  assert.equal(rollup.articles["path-school"].count, 1);
  assert.equal(rollup.atoms.one.count, 1);
  assert.equal(rollup.atoms.two.count, 1);
  assert.equal(rollup.blocks.one["b-111111111111"].count, 1);
  assert.equal(rollup.blocks.two["b-333333333333"].count, 1);
  assert.equal(rollup.atoms["never-reviewed"], undefined);
});

test("ready thread subsumes the changed-block representation at the same leaf", () => {
  const pack = reviewPack();
  const data = {
    baselines: {
      one: {
        contentHash: "0".repeat(64),
        blocks: [{ id: "b-111111111111", contentHash: "0".repeat(64) }],
      },
    },
    threads: [
      {
        number: 12,
        state: "open",
        ready: true,
        annotation: {
          atomId: "one",
          blockId: "b-111111111111",
          type: "fix-this",
        },
      },
    ],
  };
  const rollup = Core.actionableHierarchy(pack, data);
  assert.equal(rollup.total, 2);
  assert.deepEqual(
    rollup.actions.map((action) => action.id).sort(),
    [
      "changed:one:b-222222222222:none:" + "b".repeat(64),
      "thread:12:awaiting-carl",
    ]
  );
});

test("preview-only atom rolls up once through its trusted target hub", () => {
  const pack = reviewPack();
  const data = {
    baselines: {},
    threads: [{
      number: 16,
      state: "open",
      awaitingCarl: true,
      atomId: "navigating-the-app",
      blockId: "b-aaaaaaaaaaaa",
      targetAtom: {
        id: "navigating-the-app",
        title: "Navigating the app",
        hubs: ["start"],
        articles: ["path-start"],
      },
      annotation: {
        atomId: "navigating-the-app",
        blockId: "b-aaaaaaaaaaaa",
        type: "fix-this",
      },
    }],
  };
  const rollup = Core.actionableHierarchy(pack, data);
  assert.equal(rollup.total, 1);
  assert.equal(rollup.hubs.start.count, 1);
  assert.equal(rollup.articles["path-start"].count, 1);
  assert.equal(rollup.atoms["navigating-the-app"].count, 1);
  assert.equal(rollup.newContent["navigating-the-app"].count, 1);
  assert.equal(rollup.newContent["navigating-the-app"].title, "Navigating the app");
  assert.deepEqual(rollup.newContent["navigating-the-app"].articles, ["path-start"]);
  assert.equal(rollup.newContent["navigating-the-app"].actions[0].issueNumber, 16);
  assert.equal(rollup.orphans["navigating-the-app"], undefined);
});

test("target metadata never double-counts an atom already in the reviewed pack", () => {
  const pack = reviewPack();
  const data = {
    baselines: {
      one: {
        contentHash: "0".repeat(64),
        blocks: [{ id: "b-111111111111", contentHash: "0".repeat(64) }],
      },
    },
    threads: [{
      number: 17,
      state: "open",
      awaitingCarl: true,
      targetAtom: { id: "one", title: "One", hubs: ["start"] },
      annotation: {
        atomId: "one",
        blockId: "b-111111111111",
        type: "fix-this",
      },
    }],
  };
  const rollup = Core.actionableHierarchy(pack, data);
  assert.equal(rollup.total, 2);
  assert.equal(rollup.atoms.one.count, 2);
  assert.equal(rollup.newContent.one, undefined);
  assert.deepEqual(
    rollup.actions.map((action) => action.kind).sort(),
    ["changed-block", "thread"]
  );
});

test("removed baseline block becomes an atom-level navigable orphan", () => {
  const pack = reviewPack();
  const data = {
    baselines: {
      one: {
        contentHash: "0".repeat(64),
        blocks: [{ id: "b-aaaaaaaaaaaa", contentHash: "f".repeat(64) }],
      },
    },
    threads: [],
  };
  const rollup = Core.actionableHierarchy(pack, data);
  assert.equal(rollup.total, 3);
  assert.equal(rollup.orphans.one.count, 1);
  assert.equal(rollup.orphans.one.actions[0].target, "changed-or-removed");
});

test("badge values cap visually without changing accessible count", () => {
  assert.deepEqual(Core.badgeValue(7), {
    text: "7",
    label: "7 review actions waiting on you",
  });
  assert.deepEqual(Core.badgeValue(140), {
    text: "99+",
    label: "140 review actions waiting on you",
  });
});

test("private review data is inactive when signed out or Review Mode is off", () => {
  assert.equal(Core.privateReviewActive({ authenticated: true }, true), true);
  assert.equal(Core.privateReviewActive({ authenticated: true }, false), false);
  assert.equal(Core.privateReviewActive({ authenticated: false }, true), false);
  assert.equal(Core.privateReviewActive(null, true), false);
});

test("reply, resolve and mark-reviewed transitions update actionable counts", () => {
  const pack = {
    hubs: [{ id: "start", atomIds: ["one"] }],
    atoms: [{
      id: "one",
      hubs: ["start"],
      contentHash: "a".repeat(64),
      blocks: [{ id: "b-111111111111", contentHash: "a".repeat(64) }],
    }],
  };
  const thread = {
    number: 21,
    state: "open",
    awaitingCarl: true,
    annotation: {
      atomId: "one",
      blockId: "b-111111111111",
      type: "discuss-this",
    },
  };
  assert.equal(Core.actionableHierarchy(pack, { baselines: {}, threads: [thread] }).total, 1);
  assert.equal(Core.actionableHierarchy(pack, {
    baselines: {},
    threads: [{ ...thread, awaitingCarl: false, awaitingAgent: true }],
  }).total, 0);
  assert.equal(Core.actionableHierarchy(pack, {
    baselines: {},
    threads: [{ ...thread, state: "closed" }],
  }).total, 0);
  assert.equal(Core.actionableHierarchy(pack, {
    baselines: {
      one: {
        contentHash: "0".repeat(64),
        blocks: [{ id: "b-111111111111", contentHash: "0".repeat(64) }],
      },
    },
    threads: [],
  }).total, 1);
  assert.equal(Core.actionableHierarchy(pack, {
    baselines: {
      one: {
        contentHash: "a".repeat(64),
        blocks: [{ id: "b-111111111111", contentHash: "a".repeat(64) }],
      },
    },
    threads: [],
  }).total, 0);
});

test("limited markdown keeps HTML inert and links only HTTPS or HTTP", () => {
  const segments = Core.limitedMarkdown(
    "<img src=x onerror=alert(1)> javascript:alert(1)\nSee https://example.com/review."
  );
  assert.equal(
    segments.filter((part) => part.type === "link").map((part) => part.value).join(""),
    "https://example.com/review"
  );
  assert.match(segments.map((part) => part.value).join(""), /<img src=x/);
  assert.match(segments.map((part) => part.value).join(""), /javascript:alert/);
});

test("annotation validation rejects arbitrary repo-shaped input", () => {
  const valid = {
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "a".repeat(64),
    originalSnapshot: "myClick helps.",
    type: "fix-this",
    comment: "Clarify this.",
    pageUrl: "http://localhost/help",
  };
  assert.equal(Store.validateAnnotation(valid).type, "fix-this");
  assert.throws(
    () => Store.validateAnnotation({ ...valid, blockId: "../../private" }),
    /invalid blockId/
  );
  assert.throws(
    () => Store.validateAnnotation({ ...valid, type: "publish-now" }),
    /invalid annotation type/
  );
});

test("replace-this annotation requires replacement and auto-fills the note", () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick helps",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "a".repeat(64),
    originalSnapshot: "myClick helps parents.",
    type: "replace-this",
    replacement: "myClick supports",
    comment: "",
    pageUrl: "http://localhost/help",
  });
  assert.equal(annotation.type, "replace-this");
  assert.equal(annotation.replacement, "myClick supports");
  assert.match(annotation.comment, /Before/);
  assert.match(annotation.comment, /After/);
  assert.throws(
    () => Store.validateAnnotation({
      compositionId: "atom:what-myclick-is",
      atomId: "what-myclick-is",
      blockId: "b-123456789abc",
      quote: "myClick",
      packVersion: "0.4.0",
      contentHash: "a".repeat(64),
      originalSnapshot: "myClick",
      type: "replace-this",
      replacement: "",
      comment: "x",
    }),
    /replacement|required field/
  );
});

test("replaceQuoteInBlock updates text and preserves glossary wrappers", () => {
  const { JSDOM } = require("jsdom");
  const dom = new JSDOM(
    "<p data-help-block-id=\"b-1\">Join a " +
      "<span class=\"glossary-term\" data-glossary-id=\"click\">Click</span> today.</p>"
  );
  const block = dom.window.document.querySelector("p");
  Core.replaceQuoteInBlock(block, "Click", "circle");
  assert.match(block.textContent, /Join a circle today/);
  assert.ok(block.querySelector(".glossary-term"));
  assert.equal(block.querySelector(".glossary-term").textContent, "circle");
  assert.throws(
    () => Core.replaceQuoteInBlock(block, "missing quote", "x"),
    /not found|drifted/
  );
});

test("issue metadata round trips and session is authenticated encryption", () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "b".repeat(64),
    originalSnapshot: "myClick helps.",
    type: "discuss-this",
    comment: "<script>must remain text, never HTML</script>",
    pageUrl: "https://myclick.camera/help/atom.html",
  });
  assert.equal(Store.parseIssueBody(Store.issueBody(annotation)).blockId, annotation.blockId);
  const secret = "a sufficiently long test secret for review sessions";
  const sealed = Store.sealSession({ token: "private", exp: 1 }, secret);
  assert.deepEqual(Store.openSession(sealed, secret), { token: "private", exp: 1 });
  assert.throws(() => Store.openSession(sealed.slice(0, -2) + "aa", secret));
});

test("thread ownership is explicit, with ready retained as a legacy Carl-owned state", () => {
  const issue = (names, state = "open") => ({
    state,
    labels: names.map((name) => ({ name })),
  });
  assert.deepEqual(Store.threadOwnership(issue([Store.LABELS.awaitingCarl])), {
    awaitingCarl: true,
    awaitingAgent: false,
  });
  assert.deepEqual(Store.threadOwnership(issue([Store.LABELS.awaitingAgent])), {
    awaitingCarl: false,
    awaitingAgent: true,
  });
  assert.deepEqual(Store.threadOwnership(issue([Store.LABELS.ready])), {
    awaitingCarl: true,
    awaitingAgent: false,
  });
  assert.deepEqual(Store.threadOwnership(issue([Store.LABELS.awaitingCarl], "closed")), {
    awaitingCarl: false,
    awaitingAgent: false,
  });
});

test("created issue response includes a sanitized thread before list consistency", () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "c".repeat(64),
    originalSnapshot: "myClick helps.",
    type: "fix-this",
    comment: "Clarify this now.",
    pageUrl: "",
  });
  const thread = Store.threadForCreatedIssue({
    number: 42,
    state: "open",
    html_url: "https://github.com/carlheinmostert/myclick-help/issues/42",
    created_at: "2026-07-10T07:00:00Z",
    updated_at: "2026-07-10T07:00:00Z",
    author_association: "OWNER",
    user: { login: "carlheinmostert", avatar_url: "" },
    body: Store.issueBody(annotation),
    labels: [
      { name: Store.LABELS.review },
      { name: Store.LABELS.fix },
      { name: Store.LABELS.awaitingAgent },
    ],
  });
  assert.equal(thread.number, 42);
  assert.equal(thread.annotation.comment, "Clarify this now.");
  assert.equal(thread.awaitingAgent, true);
  assert.deepEqual(thread.comments, []);
});

test("thread listing fetches chronological comments after issue validation", async () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "c".repeat(64),
    originalSnapshot: "myClick helps.",
    type: "fix-this",
    comment: "Please clarify this.",
    pageUrl: "https://myclick.camera/help/atom.html",
  });
  const issue = {
    number: 42,
    state: "open",
    html_url: "https://github.com/carlheinmostert/myclick-help/issues/42",
    created_at: "2026-07-10T07:00:00Z",
    updated_at: "2026-07-10T07:10:00Z",
    author_association: "OWNER",
    user: { login: "carlheinmostert", avatar_url: "https://avatars.example/carl" },
    body: Store.issueBody(annotation),
    labels: [
      { name: Store.LABELS.review },
      { name: Store.LABELS.fix },
      { name: Store.LABELS.ready },
    ],
  };
  const originalFetch = global.fetch;
  const paths = [];
  global.fetch = async (url) => {
    paths.push(url);
    const value = url.includes("/comments?")
      ? [
          {
            id: 2,
            body: "Second reply",
            created_at: "2026-07-10T07:09:00Z",
            updated_at: "2026-07-10T07:09:00Z",
            html_url: "https://github.com/comment/2",
            author_association: "COLLABORATOR",
            user: { login: "agent-two", avatar_url: "" },
          },
          {
            id: 1,
            body: "First reply",
            created_at: "2026-07-10T07:08:00Z",
            updated_at: "2026-07-10T07:08:00Z",
            html_url: "https://github.com/comment/1",
            author_association: "MEMBER",
            user: { login: "agent-one", avatar_url: "" },
          },
        ]
      : [issue];
    return { ok: true, json: async () => value };
  };
  try {
    const threads = await Store.listThreads("token", "atom:what-myclick-is");
    assert.equal(threads[0].annotation.comment, "Please clarify this.");
    assert.equal(threads[0].stateLabel, "Ready for your review");
    assert.deepEqual(
      threads[0].comments.map((comment) => comment.author.login),
      ["agent-one", "agent-two"]
    );
    assert.ok(paths.some((path) => path.includes("/issues/42/comments")));
  } finally {
    global.fetch = originalFetch;
  }
});

test("thread summaries paint marks without fetching per-issue comments", async () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "c".repeat(64),
    originalSnapshot: "myClick helps.",
    type: "fix-this",
    comment: "Please clarify this.",
    pageUrl: "https://myclick.camera/help/atom.html",
  });
  const issue = {
    number: 42,
    state: "open",
    html_url: "https://github.com/carlheinmostert/myclick-help/issues/42",
    created_at: "2026-07-10T07:00:00Z",
    updated_at: "2026-07-10T07:10:00Z",
    author_association: "OWNER",
    user: { login: "carlheinmostert", avatar_url: "https://avatars.example/carl" },
    body: Store.issueBody(annotation),
    labels: [
      { name: Store.LABELS.review },
      { name: Store.LABELS.fix },
      { name: Store.LABELS.awaitingAgent },
    ],
  };
  const originalFetch = global.fetch;
  const paths = [];
  global.fetch = async (url) => {
    paths.push(url);
    if (String(url).includes("/comments")) {
      throw new Error("summaries must not fetch comments");
    }
    return { ok: true, json: async () => [issue] };
  };
  try {
    Store.invalidateReviewCaches();
    const threads = await Store.listThreadSummaries("token", "atom:what-myclick-is");
    assert.equal(threads.length, 1);
    assert.equal(threads[0].annotation.quote, "myClick");
    assert.equal(threads[0].annotation.blockId, "b-123456789abc");
    assert.equal(threads[0].commentsLoaded, false);
    assert.deepEqual(threads[0].comments, []);
    assert.equal(threads[0].comparison, null);
    assert.ok(!paths.some((path) => String(path).includes("/comments")));
  } finally {
    global.fetch = originalFetch;
  }
});

test("dashboard does not N+1 comment fetches for ready threads", async () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "c".repeat(64),
    originalSnapshot: "myClick helps.",
    type: "fix-this",
    comment: "Please clarify this.",
    pageUrl: "https://myclick.camera/help/atom.html",
    atomSnapshot: atomSnapshot("what-myclick-is", "a".repeat(64), [
      { id: "b-123456789abc", contentHash: "b".repeat(64), snapshot: "myClick" },
    ]),
  });
  const issue = {
    number: 42,
    state: "open",
    html_url: "https://github.com/carlheinmostert/myclick-help/issues/42",
    created_at: "2026-07-10T07:00:00Z",
    updated_at: "2026-07-10T07:10:00Z",
    author_association: "OWNER",
    user: { login: "carlheinmostert", avatar_url: "" },
    body: Store.issueBody(annotation),
    labels: [
      { name: Store.LABELS.review },
      { name: Store.LABELS.fix },
      { name: Store.LABELS.ready },
    ],
  };
  const originalFetch = global.fetch;
  const paths = [];
  global.fetch = async (url) => {
    paths.push(url);
    if (String(url).includes("/comments")) {
      throw new Error("dashboard must not fetch comments");
    }
    if (String(url).includes("labels=" + encodeURIComponent(Store.LABELS.system))) {
      return { ok: true, json: async () => [] };
    }
    return { ok: true, json: async () => [issue] };
  };
  try {
    const board = await Store.dashboard("token");
    assert.equal(board.threads.length, 1);
    assert.equal(board.threads[0].ready, true);
    assert.ok(!paths.some((path) => String(path).includes("/comments")));
  } finally {
    global.fetch = originalFetch;
  }
});

test("thread listing hides parsed comparison metadata but preserves malformed and human comments", async () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:what-myclick-is",
    atomId: "what-myclick-is",
    blockId: "b-123456789abc",
    quote: "myClick",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "c".repeat(64),
    originalSnapshot: "myClick helps.",
    type: "fix-this",
    comment: "Please clarify this.",
    pageUrl: "https://myclick.camera/help/atom.html",
  });
  const issue = {
    number: 42,
    state: "open",
    html_url: "https://github.com/carlheinmostert/myclick-help/issues/42",
    created_at: "2026-07-10T07:00:00Z",
    updated_at: "2026-07-10T07:10:00Z",
    author_association: "OWNER",
    user: { login: "carlheinmostert", avatar_url: "" },
    body: Store.issueBody(annotation),
    labels: [
      { name: Store.LABELS.review },
      { name: Store.LABELS.fix },
      { name: Store.LABELS.ready },
    ],
  };
  const before = atomSnapshot("what-myclick-is", "a".repeat(64), [
    { id: "b-123456789abc", contentHash: "b".repeat(64) },
  ]);
  const metadata = Store.comparisonMetadataComment({
    schemaVersion: 1,
    batchId: "review-2026-07-10",
    atomId: "what-myclick-is",
    issueNumber: 42,
    pullRequest: {
      number: 12,
      url: "https://github.com/carlheinmostert/myclick-help/pull/12",
    },
    preview: {
      baseUrl: "https://myclick-abc-carlheinmosterts-projects.vercel.app",
      packUrl: "https://myclick-abc-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
      packSha256: "e".repeat(64),
    },
    commits: { base: "a".repeat(40), head: "b".repeat(40) },
    before: { source: "comment-created", atom: before },
    after: { atom: before },
    createdAt: "2026-07-10T08:00:00.000Z",
  });
  const malformed = "<!-- myclick-help-review-comparison:v1\n{not json}\n-->";
  const originalFetch = global.fetch;
  global.fetch = async (url) => ({
    ok: true,
    json: async () => url.includes("/comments?")
      ? [
          {
            id: 1, body: "Human first", created_at: "2026-07-10T07:01:00Z",
            updated_at: "2026-07-10T07:01:00Z", html_url: "https://github.com/comment/1",
            author_association: "MEMBER", user: { login: "human", avatar_url: "" },
          },
          {
            id: 2, body: metadata, created_at: "2026-07-10T07:02:00Z",
            updated_at: "2026-07-10T07:02:00Z", html_url: "https://github.com/comment/2",
            author_association: "MEMBER", user: { login: "machine", avatar_url: "" },
          },
          {
            id: 3, body: malformed, created_at: "2026-07-10T07:03:00Z",
            updated_at: "2026-07-10T07:03:00Z", html_url: "https://github.com/comment/3",
            author_association: "MEMBER", user: { login: "diagnostic", avatar_url: "" },
          },
          {
            id: 4, body: "Human last", created_at: "2026-07-10T07:04:00Z",
            updated_at: "2026-07-10T07:04:00Z", html_url: "https://github.com/comment/4",
            author_association: "MEMBER", user: { login: "human", avatar_url: "" },
          },
        ]
      : [issue],
  });
  try {
    const threads = await Store.listThreads("token", "atom:what-myclick-is");
    assert.deepEqual(
      threads[0].comments.map((comment) => comment.body),
      ["Human first", malformed, "Human last"]
    );
  } finally {
    global.fetch = originalFetch;
  }
});

test("reply mutation rejects non-review issues before commenting", async () => {
  const originalFetch = global.fetch;
  const requests = [];
  global.fetch = async (url, options) => {
    requests.push({ url, method: (options && options.method) || "GET" });
    return {
      ok: true,
      json: async () => ({
        number: 7,
        body: "ordinary issue",
        labels: [],
      }),
    };
  };
  try {
    await assert.rejects(
      Store.replyToThread("token", 7, "Must not post"),
      /not a Help review conversation/
    );
    assert.equal(requests.filter((request) => request.method === "POST").length, 0);
  } finally {
    global.fetch = originalFetch;
  }
});

function atomSnapshot(id, hash, blocks) {
  return {
    id,
    title: id === "one" ? "Before title" : "After title",
    summary: "A complete atom snapshot.",
    hubs: ["start"],
    bodyHtml: "<p data-help-block-id=\"" + blocks[0].id +
      "\" data-help-content-hash=\"" + blocks[0].contentHash + "\">Safe text</p>",
    contentHash: hash,
    blocks,
  };
}

test("comparison aligns stable ids and classifies changed, added and deleted blocks", () => {
  const before = [
    { id: "b-111111111111", contentHash: "a", snapshot: "same" },
    { id: "b-222222222222", contentHash: "b", snapshot: "old" },
    { id: "b-333333333333", contentHash: "c", snapshot: "deleted" },
  ];
  const after = [
    { id: "b-111111111111", contentHash: "a", snapshot: "same" },
    { id: "b-222222222222", contentHash: "d", snapshot: "new" },
    { id: "b-444444444444", contentHash: "e", snapshot: "added" },
  ];
  assert.deepEqual(
    Core.alignAtomBlocks(before, after).map((row) => row.status),
    ["aligned", "changed", "deleted", "added"]
  );
});

test("comparison alignment gracefully falls back to a unique unchanged content hash", () => {
  const rows = Core.alignAtomBlocks(
    [{ id: "b-111111111111", contentHash: "same", snapshot: "kept" }],
    [{ id: "b-999999999999", contentHash: "same", snapshot: "kept" }]
  );
  assert.equal(rows.length, 1);
  assert.equal(rows[0].status, "aligned");
  assert.equal(rows[0].strategy, "content-hash");
});

test("comparison mobile layout never squeezes before and after columns", () => {
  assert.deepEqual(Core.comparisonLayout(1200, "side-by-side", "after"), {
    mode: "side-by-side",
    narrow: false,
    showBefore: true,
    showAfter: true,
  });
  assert.deepEqual(Core.comparisonLayout(540, "side-by-side", "after"), {
    mode: "side-by-side",
    narrow: true,
    showBefore: false,
    showAfter: true,
  });
  assert.equal(Core.comparisonLayout(540, "side-by-side", "before").showBefore, true);
});

test("synchronized scroll guard prevents feedback loops", () => {
  const listeners = {};
  const pane = (name) => ({
    name,
    scrollTop: 0,
    scrollHeight: 1000,
    clientHeight: 100,
    addEventListener(type, callback) { listeners[name + ":" + type] = callback; },
    removeEventListener() {},
  });
  const before = pane("before");
  const after = pane("after");
  const sync = Core.synchronizeScroll(before, after);
  before.scrollTop = 450;
  listeners["before:scroll"]();
  assert.equal(after.scrollTop, 450);
  listeners["after:scroll"]();
  assert.equal(before.scrollTop, 450);
  sync.destroy();
});

test("review item deep links preserve review, issue and focus without forcing compare", () => {
  assert.equal(
    Core.comparisonUrl("atom.html?id=one&from=hub%3Astart", 8, "b-111111111111"),
    "atom.html?id=one&from=hub%3Astart&review=1&issue=8&focus=b-111111111111"
  );
});

test("before snapshot selection prioritizes last-reviewed atom then comment-created atom", () => {
  const baselineAtom = atomSnapshot("one", "a".repeat(64), [
    { id: "b-111111111111", contentHash: "b".repeat(64) },
  ]);
  const commentAtom = atomSnapshot("one", "c".repeat(64), [
    { id: "b-111111111111", contentHash: "d".repeat(64) },
  ]);
  assert.equal(
    Store.selectBeforeSnapshot({ atomSnapshot: baselineAtom }, { atomSnapshot: commentAtom }).source,
    "last-reviewed"
  );
  assert.equal(
    Store.selectBeforeSnapshot(null, { atomSnapshot: commentAtom }).source,
    "comment-created"
  );
  assert.throws(() => Store.selectBeforeSnapshot(null, {}), /full atom snapshot/);
});

test("structured comparison metadata preserves preview pack and commit identity", () => {
  const before = atomSnapshot("one", "a".repeat(64), [
    { id: "b-111111111111", contentHash: "b".repeat(64) },
  ]);
  const after = atomSnapshot("one", "c".repeat(64), [
    { id: "b-111111111111", contentHash: "d".repeat(64) },
  ]);
  const metadata = Store.validateComparisonMetadata({
    schemaVersion: 1,
    batchId: "review-2026-07-10",
    atomId: "one",
    issueNumber: 8,
    pullRequest: {
      number: 12,
      url: "https://github.com/carlheinmostert/myclick-help/pull/12",
    },
    preview: {
      baseUrl: "https://myclick-abc-carlheinmosterts-projects.vercel.app",
      packUrl: "https://myclick-abc-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
      packSha256: "e".repeat(64),
    },
    commits: { base: "a".repeat(40), head: "b".repeat(40) },
    before: { source: "comment-created", atom: before },
    after: { atom: after },
    createdAt: "2026-07-10T08:00:00.000Z",
  });
  assert.equal(metadata.preview.packUrl.endsWith("/help/pack/pack.json"), true);
  assert.equal(metadata.after.atom.contentHash, "c".repeat(64));
  assert.deepEqual(
    Store.parseComparisonMetadata(Store.comparisonMetadataComment(metadata)).commits,
    metadata.commits
  );
});

test("atom snapshots preserve plural diagrams and normalize legacy singular diagrams", () => {
  const diagrams = [
    {
      id: "app-navigation-ring",
      alt: "App navigation ring",
      svg: '<svg viewBox="0 0 10 10"><title>App navigation ring</title><path d="M0 0h10v10z"/></svg>',
      reviewBlockId: "b-123456789abc",
      contentHash: "1".repeat(64),
      hotspots: [{ x: 0, y: 0, w: 0.5, h: 0.5, label: "Open", atomId: "one" }],
    },
    {
      id: "floating-toolbar-anatomy",
      alt: "Floating toolbar anatomy",
      svg: '<svg viewBox="0 0 10 10"><title>Floating toolbar anatomy</title><circle cx="5" cy="5" r="4"/></svg>',
      reviewBlockId: "b-abcdefabcdef",
      contentHash: "2".repeat(64),
      hotspots: [],
    },
  ];
  const plural = Store.validateAtomSnapshot({
    ...atomSnapshot("one", "a".repeat(64), [
      { id: "b-111111111111", contentHash: "b".repeat(64) },
    ]),
    diagramSnapshots: diagrams,
  }, "one");
  assert.deepEqual(plural.diagramSnapshots.map((diagram) => diagram.id), [
    "app-navigation-ring",
    "floating-toolbar-anatomy",
  ]);
  const legacy = Store.validateAtomSnapshot({
    ...atomSnapshot("one", "a".repeat(64), [
      { id: "b-111111111111", contentHash: "b".repeat(64) },
    ]),
    diagramSnapshot: diagrams[0],
  }, "one");
  assert.equal(legacy.diagramSnapshots.length, 1);
  assert.equal(legacy.diagramSnapshots[0].id, "app-navigation-ring");
});

test("new atoms accept an explicit not-present Before snapshot", () => {
  const emptyBefore = atomSnapshot("one", "a".repeat(64), [
    { id: "b-111111111111", contentHash: "b".repeat(64) },
  ]);
  const after = atomSnapshot("one", "c".repeat(64), [
    { id: "b-111111111111", contentHash: "d".repeat(64) },
  ]);
  const metadata = Store.validateComparisonMetadata({
    schemaVersion: 1,
    batchId: "new-atom-review",
    atomId: "one",
    issueNumber: 16,
    pullRequest: {
      number: 15,
      url: "https://github.com/carlheinmostert/myclick-help/pull/15",
    },
    preview: {
      baseUrl: "https://myclick-new-atom-carlheinmosterts-projects.vercel.app",
      packUrl: "https://myclick-new-atom-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
      packSha256: "e".repeat(64),
    },
    commits: { base: "a".repeat(40), head: "b".repeat(40) },
    before: { source: "not-present", atom: emptyBefore },
    after: { atom: after },
    createdAt: "2026-07-10T08:00:00.000Z",
  });
  assert.equal(metadata.before.source, "not-present");
});

test("comparison child annotation inherits durable After metadata and target", () => {
  const after = atomSnapshot("one", "c".repeat(64), [
    {
      id: "b-111111111111",
      contentHash: "d".repeat(64),
      snapshot: "Current preview words only.",
    },
  ]);
  const comparison = Store.validateComparisonMetadata({
    schemaVersion: 1,
    batchId: "review-2026-07-10",
    atomId: "one",
    issueNumber: 16,
    pullRequest: {
      number: 15,
      url: "https://github.com/carlheinmostert/myclick-help/pull/15",
    },
    preview: {
      baseUrl: "https://myclick-new-atom-carlheinmosterts-projects.vercel.app",
      packUrl: "https://myclick-new-atom-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
      packSha256: "e".repeat(64),
    },
    commits: { base: "a".repeat(40), head: "b".repeat(40) },
    before: {
      source: "not-present",
      atom: {
        id: "one",
        title: "Before title",
        summary: "Not present.",
        hubs: ["start"],
        bodyHtml: "",
        contentHash: "f".repeat(64),
        blocks: [],
      },
    },
    after: { atom: after },
    createdAt: "2026-07-10T08:00:00.000Z",
  });
  const annotation = Store.comparisonChildAnnotation({
    parentIssueNumber: 16,
    comparisonSide: "after",
    atomId: "one",
    blockId: "b-111111111111",
    quote: "preview words",
    prefix: "Current ",
    suffix: " only.",
    type: "fix-this",
    comment: "Clarify this.",
  }, comparison);
  assert.equal(annotation.originalSnapshot, "Current preview words only.");
  assert.equal(annotation.contentHash, "d".repeat(64));
  assert.equal(annotation.atomSnapshot.contentHash, "c".repeat(64));
  assert.deepEqual(annotation.reviewContext, {
    kind: "comparison-after",
    parentIssueNumber: 16,
    batchId: "review-2026-07-10",
    pullRequest: comparison.pullRequest,
    preview: comparison.preview,
    commits: comparison.commits,
  });
  assert.equal(Store.reviewContextMatches(annotation.reviewContext, comparison), true);
  assert.equal(Store.reviewContextMatches({
    ...annotation.reviewContext,
    pullRequest: { number: 999, url: "https://example.invalid" },
  }, comparison), false);
});

test("comparison child annotation rejects Before, arbitrary blocks and stale quotes", () => {
  const after = atomSnapshot("one", "c".repeat(64), [
    {
      id: "b-111111111111",
      contentHash: "d".repeat(64),
      snapshot: "Current preview words only.",
    },
  ]);
  const comparison = Store.validateComparisonMetadata({
    schemaVersion: 1,
    batchId: "review-2026-07-10",
    atomId: "one",
    issueNumber: 8,
    pullRequest: {
      number: 12,
      url: "https://github.com/carlheinmostert/myclick-help/pull/12",
    },
    preview: {
      baseUrl: "https://myclick-existing-carlheinmosterts-projects.vercel.app",
      packUrl: "https://myclick-existing-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
      packSha256: "e".repeat(64),
    },
    commits: { base: "a".repeat(40), head: "b".repeat(40) },
    before: { source: "comment-created", atom: after },
    after: { atom: after },
    createdAt: "2026-07-10T08:00:00.000Z",
  });
  const valid = {
    parentIssueNumber: 8,
    comparisonSide: "after",
    atomId: "one",
    blockId: "b-111111111111",
    quote: "preview words",
    type: "discuss-this",
    comment: "Discuss this.",
  };
  assert.throws(
    () => Store.comparisonChildAnnotation({ ...valid, comparisonSide: "before" }, comparison),
    /After comparison/
  );
  assert.throws(
    () => Store.comparisonChildAnnotation({ ...valid, blockId: "b-222222222222" }, comparison),
    /durable After snapshot/
  );
  assert.throws(
    () => Store.comparisonChildAnnotation({ ...valid, quote: "obsolete words" }, comparison),
    /durable After block/
  );
});

test("review target metadata keeps only current manifest hubs and rejects malformed targets", () => {
  const target = Store.reviewTargetMetadata(
    atomSnapshot("one", "c".repeat(64), [
      { id: "b-111111111111", contentHash: "d".repeat(64) },
    ]),
    "one",
    new Set(["start"])
  );
  assert.deepEqual(target, {
    id: "one",
    title: "Before title",
    hubs: ["start"],
    articles: [],
  });
  assert.throws(
    () => Store.reviewTargetMetadata({
      ...atomSnapshot("one", "c".repeat(64), [
        { id: "b-111111111111", contentHash: "d".repeat(64) },
      ]),
      hubs: ["not-a-current-hub"],
    }, "one", new Set(["start"])),
    /current Help hub/
  );
  assert.throws(
    () => Store.reviewTargetMetadata({
      ...atomSnapshot("one", "c".repeat(64), [
        { id: "b-111111111111", contentHash: "d".repeat(64) },
      ]),
      id: "../../private",
    }, "one", new Set(["start"])),
    /invalid atom snapshot id/
  );
});

test("dashboard derives preview-only target metadata from the durable After snapshot", async () => {
  const annotation = Store.validateAnnotation({
    compositionId: "atom:navigating-the-app",
    atomId: "navigating-the-app",
    blockId: "b-123456789abc",
    quote: "Navigate",
    prefix: "",
    suffix: "",
    packVersion: "0.4.0",
    contentHash: "a".repeat(64),
    originalSnapshot: "Navigate",
    type: "fix-this",
    comment: "Add this topic.",
    pageUrl: "https://myclick.camera/help/atom.html?id=navigating-the-app",
  });
  const emptyBefore = {
    id: "navigating-the-app",
    title: "Navigating the app",
    summary: "Not present in your reviewed version.",
    hubs: ["getting-oriented"],
    bodyHtml: "",
    contentHash: "b".repeat(64),
    blocks: [],
  };
  const after = {
    ...emptyBefore,
    summary: "Move around myClick.",
    bodyHtml: '<p data-help-block-id="b-123456789abc" data-help-content-hash="' +
      "c".repeat(64) + '">Use the tab bar.</p>',
    contentHash: "d".repeat(64),
    blocks: [{ id: "b-123456789abc", contentHash: "c".repeat(64) }],
  };
  const comparison = Store.comparisonMetadataComment({
    schemaVersion: 1,
    batchId: "new-atom-review",
    atomId: "navigating-the-app",
    issueNumber: 16,
    pullRequest: {
      number: 15,
      url: "https://github.com/carlheinmostert/myclick-help/pull/15",
    },
    preview: {
      baseUrl: "https://myclick-new-atom-carlheinmosterts-projects.vercel.app",
      packUrl: "https://myclick-new-atom-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
      packSha256: "e".repeat(64),
    },
    commits: { base: "a".repeat(40), head: "b".repeat(40) },
    before: { source: "not-present", atom: emptyBefore },
    after: { atom: after },
    createdAt: "2026-07-10T08:00:00.000Z",
  });
  const issue = {
    number: 16,
    state: "open",
    body: Store.issueBody(annotation),
    labels: [
      { name: Store.LABELS.review },
      { name: Store.LABELS.fix },
      { name: Store.LABELS.awaitingCarl },
    ],
  };
  const originalFetch = global.fetch;
  global.fetch = async (url) => {
    let value;
    if (url.includes("/issues/16/comments")) value = [{ body: comparison }];
    else if (url.includes("labels=help-review%3Asystem")) value = [];
    else value = [issue];
    return { ok: true, json: async () => value };
  };
  try {
    const value = await Store.dashboard("token", new Set(["getting-oriented"]));
    assert.deepEqual(value.threads[0].targetAtom, {
      id: "navigating-the-app",
      title: "Navigating the app",
      hubs: ["getting-oriented"],
      articles: [],
    });
  } finally {
    global.fetch = originalFetch;
  }
});

test("preview URL allowlist blocks SSRF, credentials and deceptive hosts", () => {
  assert.equal(
    Store.previewUrlAllowed("https://myclick.camera/help/pack/pack.json", true),
    true
  );
  assert.equal(
    Store.previewUrlAllowed(
      "https://myclick-abc-carlheinmosterts-projects.vercel.app/help/pack/pack.json",
      true
    ),
    true
  );
  assert.equal(Store.previewUrlAllowed("https://myclick.camera.evil.example/help/pack/pack.json"), false);
  assert.equal(Store.previewUrlAllowed("http://127.0.0.1:9999/private"), false);
  assert.equal(Store.previewUrlAllowed("https://user:pass@myclick.camera/help/pack/pack.json"), false);
});

test("atom lifecycle: live pack atoms start Approved; new atoms Require review", () => {
  const pack = reviewPack();
  assert.equal(
    Core.resolveAtomLifecycle("one", pack, { baselines: {}, threads: [] }).phase,
    "approved"
  );
  assert.equal(
    Core.resolveAtomLifecycle("brand-new", pack, { baselines: {}, threads: [] }, {
      isNewContent: true,
    }).phase,
    "require-review"
  );
});

test("atom lifecycle: Start review and Fix this enter In review Your turn", () => {
  const pack = reviewPack();
  const started = Core.resolveAtomLifecycle("one", pack, {
    baselines: {
      one: { status: "in-review", turn: "your-turn", contentHash: "1".repeat(64) },
    },
    threads: [],
  });
  assert.equal(started.status, "in-review");
  assert.equal(started.phase, "your-turn");
  assert.equal(started.canApprove, true);

  const viaFix = Core.resolveAtomLifecycle("one", pack, {
    baselines: {},
    threads: [{
      atomId: "one",
      state: "open",
      awaitingAgent: true,
      annotation: { atomId: "one", type: "fix-this" },
    }],
  });
  assert.equal(viaFix.status, "in-review");
  assert.equal(viaFix.phase, "waiting-agent");
  assert.equal(viaFix.canApprove, false);
});

test("atom lifecycle: Build waits; Ready returns Your turn; Approve blocked by Fix this", () => {
  const pack = reviewPack();
  const waiting = Core.resolveAtomLifecycle("one", pack, {
    baselines: {
      one: { status: "in-review", turn: "waiting-for-agent", contentHash: "1".repeat(64) },
    },
    threads: [{
      atomId: "one",
      state: "open",
      awaitingAgent: true,
      annotation: { atomId: "one", type: "fix-this" },
    }],
  }, { buildStatus: "queued" });
  assert.equal(waiting.phase, "waiting-agent");

  const cancelled = Core.resolveAtomLifecycle("one", pack, {
    baselines: {
      one: { status: "in-review", turn: "your-turn", contentHash: "1".repeat(64) },
    },
    threads: [{
      atomId: "one",
      state: "open",
      awaitingAgent: true,
      annotation: { atomId: "one", type: "fix-this" },
    }],
  }, { buildStatus: "cancelled" });
  assert.equal(cancelled.status, "in-review");
  assert.equal(cancelled.phase, "your-turn");

  const ready = Core.resolveAtomLifecycle("one", pack, {
    baselines: {
      one: { status: "in-review", turn: "waiting-for-agent", contentHash: "1".repeat(64) },
    },
    threads: [{
      atomId: "one",
      state: "open",
      awaitingCarl: true,
      ready: true,
      annotation: { atomId: "one", type: "fix-this" },
    }],
  });
  assert.equal(ready.phase, "your-turn");
  assert.equal(ready.canApprove, false);

  const discussOnly = Core.resolveAtomLifecycle("one", pack, {
    baselines: {
      one: { status: "in-review", turn: "your-turn", contentHash: "1".repeat(64) },
    },
    threads: [{
      atomId: "one",
      state: "open",
      awaitingAgent: true,
      annotation: { atomId: "one", type: "discuss-this" },
    }],
  });
  assert.equal(discussOnly.canApprove, true);
});

test("atom lifecycle: agent content change on Approved → Require review", () => {
  const pack = reviewPack();
  const life = Core.resolveAtomLifecycle("one", pack, {
    baselines: {
      one: {
        status: "approved",
        contentHash: "0".repeat(64),
        blocks: [{ id: "b-111111111111", contentHash: "0".repeat(64) }],
      },
    },
    threads: [],
  });
  assert.equal(life.status, "require-review");
  assert.equal(life.phase, "require-review");
});

test("atom lifecycle: legacy reviewed baseline migrates to Approved when hash matches", () => {
  const pack = reviewPack();
  const life = Core.resolveAtomLifecycle("one", pack, {
    baselines: {
      one: {
        contentHash: "1".repeat(64),
        blocks: [
          { id: "b-111111111111", contentHash: "a".repeat(64) },
          { id: "b-222222222222", contentHash: "b".repeat(64) },
        ],
      },
    },
    threads: [],
  });
  assert.equal(life.status, "approved");
  assert.equal(life.phase, "approved");
});
