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
