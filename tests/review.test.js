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
