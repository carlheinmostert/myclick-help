#!/usr/bin/env node
"use strict";

/**
 * Local Review server bridge for Build / Publish / Fix-it actions.
 * Auth: `gh auth token`. Prints JSON on stdout.
 */

const { execFileSync } = require("node:child_process");
const Store = require("../.help-review-server/review_store");

function token() {
  const fromEnv = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
  if (fromEnv) return fromEnv.trim();
  return execFileSync("gh", ["auth", "token"], { encoding: "utf8" }).trim();
}

function userFromLogin(login) {
  return { login: login || "local-reviewer" };
}

async function main() {
  const [command, ...args] = process.argv.slice(2);
  const authToken = token();
  let result;
  if (command === "atom-actions") {
    result = await Store.atomActions(authToken, args[0]);
  } else if (command === "request-build") {
    result = await Store.requestBuild(authToken, args[0], userFromLogin(args[1]));
  } else if (command === "cancel-build") {
    result = await Store.cancelBuild(authToken, args[0], userFromLogin(args[1]));
  } else if (command === "request-publish") {
    result = await Store.requestPublish(authToken, args[0], userFromLogin(args[1]));
  } else if (command === "request-discuss") {
    result = await Store.requestDiscussReply(authToken, Number(args[0]), userFromLogin(args[1]));
  } else if (command === "promote-thread") {
    result = { thread: await Store.promoteDiscussToFix(authToken, Number(args[0])) };
  } else {
    throw new Error("unknown command: " + command);
  }
  process.stdout.write(JSON.stringify(result));
}

main().catch((error) => {
  process.stderr.write(String(error && error.message ? error.message : error));
  process.exit(1);
});
