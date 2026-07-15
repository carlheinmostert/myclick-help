"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const Workflow = require("../.help-review-server/review_workflow");

function thread(partial) {
  return Object.assign({
    number: 1,
    state: "open",
    awaitingAgent: true,
    awaitingCarl: false,
    annotation: { type: "fix-this", atomId: "what-myclick-is" },
    comparison: null,
  }, partial);
}

test("build enables only for open Fix this awaiting agent on this atom", () => {
  const threads = [
    thread({ number: 8, awaitingAgent: true }),
    thread({
      number: 9,
      annotation: { type: "discuss-this", atomId: "what-myclick-is" },
    }),
    thread({
      number: 10,
      annotation: { type: "fix-this", atomId: "other-atom" },
    }),
    thread({
      number: 11,
      awaitingAgent: false,
      awaitingCarl: true,
    }),
  ];
  const state = Workflow.buildActionState(threads, [], "what-myclick-is");
  assert.equal(state.enabled, true);
  assert.deepEqual(state.issueNumbers, [8]);
  assert.match(state.timing, /10–15/);
});

test("build disables while a build request is queued", () => {
  const threads = [thread({ number: 8 })];
  const requests = [
    Workflow.createWorkflowRequest({
      id: "build-1",
      kind: "build",
      status: "queued",
      atomId: "what-myclick-is",
      issueNumbers: [8],
      requestedBy: "carl",
    }),
  ];
  const state = Workflow.buildActionState(threads, requests, "what-myclick-is");
  assert.equal(state.enabled, false);
  assert.equal(state.statusLabel, "Queued for agent");
  assert.equal(state.cancelEnabled, true);
  assert.match(state.reason, /already queued/);
});

test("cancelActiveBuildRequests marks queued and building builds cancelled", () => {
  const requests = [
    Workflow.createWorkflowRequest({
      id: "build-1",
      kind: "build",
      status: "queued",
      atomId: "what-myclick-is",
      issueNumbers: [8],
      requestedBy: "carl",
    }),
    Workflow.createWorkflowRequest({
      id: "build-2",
      kind: "build",
      status: "building",
      atomId: "what-myclick-is",
      issueNumbers: [9],
      requestedBy: "carl",
    }),
    Workflow.createWorkflowRequest({
      id: "build-other",
      kind: "build",
      status: "queued",
      atomId: "other-atom",
      issueNumbers: [10],
      requestedBy: "carl",
    }),
    Workflow.createWorkflowRequest({
      id: "build-ready",
      kind: "build",
      status: "ready",
      atomId: "what-myclick-is",
      issueNumbers: [11],
      requestedBy: "carl",
    }),
  ];
  const result = Workflow.cancelActiveBuildRequests(
    requests,
    "what-myclick-is",
    { message: "Build cancelled — your turn", updatedAt: "2026-07-12T10:00:00Z" }
  );
  assert.equal(result.cancelled.length, 2);
  assert.equal(result.requests[0].status, "cancelled");
  assert.equal(result.requests[0].message, "Build cancelled — your turn");
  assert.equal(result.requests[1].status, "cancelled");
  assert.equal(result.requests[2].status, "queued");
  assert.equal(result.requests[3].status, "ready");
  const after = Workflow.buildActionState(
    [thread({ number: 8 })],
    result.requests,
    "what-myclick-is"
  );
  assert.equal(after.cancelEnabled, false);
  assert.equal(after.enabled, true);
});

test("statusLabelFor includes Cancelled", () => {
  assert.equal(
    Workflow.statusLabelFor({ status: "cancelled" }),
    "Cancelled"
  );
});

test("publish enables only when every fix thread for the batch PR is closed", () => {
  const pull = {
    number: 12,
    url: "https://github.com/carlheinmostert/myclick-help/pull/12",
  };
  const threads = [
    thread({
      number: 8,
      state: "closed",
      awaitingAgent: false,
      awaitingCarl: false,
      comparison: { pullRequest: pull },
    }),
    thread({
      number: 9,
      state: "closed",
      awaitingAgent: false,
      awaitingCarl: false,
      comparison: { pullRequest: pull },
    }),
  ];
  const state = Workflow.publishActionState(threads, [], "what-myclick-is");
  assert.equal(state.enabled, true);
  assert.equal(state.pullRequest.number, 12);
  assert.deepEqual(state.issueNumbers.sort(), [8, 9]);
  assert.match(state.timing, /3–8/);
});

test("publish disables while a Ready fix thread for the batch remains open", () => {
  const pull = {
    number: 12,
    url: "https://github.com/carlheinmostert/myclick-help/pull/12",
  };
  const threads = [
    thread({
      number: 8,
      state: "closed",
      awaitingAgent: false,
      awaitingCarl: false,
      comparison: { pullRequest: pull },
    }),
    thread({
      number: 9,
      state: "open",
      awaitingAgent: false,
      awaitingCarl: true,
      comparison: { pullRequest: pull },
    }),
  ];
  const state = Workflow.publishActionState(threads, [], "what-myclick-is");
  assert.equal(state.enabled, false);
  assert.match(state.reason, /Resolve Ready/);
});

test("createWorkflowRequest validates build and publish shapes", () => {
  const build = Workflow.createWorkflowRequest({
    kind: "build",
    atomId: "what-myclick-is",
    issueNumbers: [8, 9],
    requestedBy: "carl",
  });
  assert.equal(build.status, "queued");
  assert.equal(build.message, "Queued for agent");
  assert.throws(
    () => Workflow.createWorkflowRequest({ kind: "build", atomId: "x", issueNumbers: [] }),
    /at least one issue/
  );
  assert.throws(
    () => Workflow.createWorkflowRequest({
      kind: "publish",
      atomId: "what-myclick-is",
      issueNumbers: [8],
    }),
    /pull request/
  );
});

test("canPromoteDiscuss only for open discuss threads", () => {
  assert.equal(
    Workflow.canPromoteDiscuss(thread({
      annotation: { type: "discuss-this", atomId: "what-myclick-is" },
    })),
    true
  );
  assert.equal(
    Workflow.canPromoteDiscuss(thread({
      state: "closed",
      annotation: { type: "discuss-this", atomId: "what-myclick-is" },
    })),
    false
  );
  assert.equal(Workflow.canPromoteDiscuss(thread({})), false);
});

test("atomActionsState surfaces discuss queue separately from build", () => {
  const threads = [
    thread({
      number: 20,
      annotation: { type: "discuss-this", atomId: "what-myclick-is" },
      awaitingAgent: true,
    }),
  ];
  const actions = Workflow.atomActionsState(threads, [], "what-myclick-is");
  assert.equal(actions.build.enabled, false);
  assert.equal(actions.discussQueued.length, 1);
  assert.equal(actions.discussQueued[0].issueNumber, 20);
});

test("parseWorkflowStore round-trips durable queue JSON", () => {
  const stored = {
    schemaVersion: 1,
    requests: [
      Workflow.createWorkflowRequest({
        id: "build-abc",
        kind: "build",
        atomId: "what-myclick-is",
        issueNumbers: [8],
        requestedBy: "carl",
      }),
    ],
  };
  const parsed = Workflow.parseWorkflowStore(JSON.stringify(stored));
  assert.equal(parsed.requests[0].id, "build-abc");
  assert.equal(parsed.requests[0].kind, "build");
});
