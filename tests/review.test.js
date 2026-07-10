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
