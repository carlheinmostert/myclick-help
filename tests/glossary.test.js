"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

class ClassList {
  constructor() {
    this.values = new Set();
  }

  add(value) {
    this.values.add(value);
  }

  remove(value) {
    this.values.delete(value);
  }

  contains(value) {
    return this.values.has(value);
  }
}

class TextNode {
  constructor(value) {
    this.nodeType = 3;
    this.nodeValue = value;
  }

  get textContent() {
    return this.nodeValue;
  }
}

class Element {
  constructor(tagName, text) {
    this.tagName = tagName.toUpperCase();
    this.nodeType = 1;
    this.childNodes = [];
    this.attributes = {};
    this.dataset = {};
    this.classList = new ClassList();
    this.listeners = {};
    this.style = {};
    this.offsetWidth = 240;
    this.offsetHeight = 100;
    if (text) this.appendChild(new TextNode(text));
  }

  appendChild(node) {
    this.childNodes.push(node);
    node.parentElement = this;
    return node;
  }

  insertBefore(node, before) {
    const index = this.childNodes.indexOf(before);
    this.childNodes.splice(index < 0 ? 0 : index, 0, node);
    node.parentElement = this;
    return node;
  }

  remove() {
    if (!this.parentElement) return;
    this.parentElement.childNodes = this.parentElement.childNodes.filter(
      (node) => node !== this
    );
  }

  setAttribute(name, value) {
    this.attributes[name] = String(value);
    if (name.startsWith("data-")) {
      const key = name
        .slice(5)
        .replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
      this.dataset[key] = String(value);
    }
  }

  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name]
      : null;
  }

  removeAttribute(name) {
    delete this.attributes[name];
  }

  addEventListener(type, listener) {
    this.listeners[type] = listener;
  }

  click() {
    if (this.listeners.click) {
      this.listeners.click({
        preventDefault() {},
        stopPropagation() {},
      });
    }
  }

  querySelector() {
    return null;
  }

  querySelectorAll() {
    return [];
  }

  getBoundingClientRect() {
    return { top: 20, bottom: 40, left: 20 };
  }

  get firstChild() {
    return this.childNodes[0] || null;
  }

  get children() {
    return this.childNodes.filter((node) => node.nodeType === 1);
  }

  get textContent() {
    return this.childNodes.map((node) => node.textContent || "").join("");
  }

  set textContent(value) {
    this.childNodes = [new TextNode(String(value))];
  }

  set className(value) {
    this._className = value;
    String(value)
      .split(/\s+/)
      .filter(Boolean)
      .forEach((name) => this.classList.add(name));
  }

  get className() {
    return this._className || "";
  }
}

function loadApp() {
  const body = new Element("body");
  const document = {
    body,
    documentElement: { clientWidth: 1000 },
    createElement(tagName) {
      return new Element(tagName);
    },
    createTextNode(value) {
      return new TextNode(value);
    },
    addEventListener() {},
    dispatchEvent() {},
    getElementById() {
      return null;
    },
    querySelectorAll() {
      return [];
    },
  };
  const window = {
    innerHeight: 800,
    scrollX: 0,
    scrollY: 0,
  };
  const context = vm.createContext({
    console,
    CustomEvent: class {},
    document,
    fetch: async () => {
      throw new Error("Unexpected fetch");
    },
    location: { hostname: "localhost", pathname: "/", search: "" },
    URLSearchParams,
    window,
  });
  vm.runInContext(
    fs.readFileSync(path.join(__dirname, "../web/app.js"), "utf8"),
    context
  );
  return { body, hooks: window.HelpApp._test };
}

function glossaryTrigger(label, id = "normal-mode") {
  const trigger = new Element("span");
  trigger.className = "glossary-term";
  trigger.setAttribute("role", "button");
  trigger.setAttribute("tabindex", "0");
  trigger.setAttribute("data-glossary-id", id);
  trigger.appendChild(new TextNode(label));
  return trigger;
}

function bind(hooks, trigger, term) {
  hooks.indexGlossary({ glossary: [term] });
  hooks.bindGlossary({
    querySelectorAll() {
      return [trigger];
    },
  });
}

function popup(body) {
  return body.children.find((child) => child.classList.contains("glossary-popup"));
}

test("glossary popup keeps the clicked heading with Review Mode off", () => {
  const { body, hooks } = loadApp();
  const trigger = glossaryTrigger("Normal Mode");
  bind(hooks, trigger, {
    id: "normal-mode",
    forms: ["Normal Mode"],
    definition: "The exception.",
  });

  trigger.click();

  assert.equal(popup(body).children[0].textContent, "Normal Mode");
  assert.equal(trigger.getAttribute("aria-label"), "Normal Mode definition");
  assert.equal(popup(body).getAttribute("aria-label"), "Normal Mode definition");
});

test("a coined term says it is our word; an ordinary term says nothing extra", () => {
  const coined = loadApp();
  const coinedTrigger = glossaryTrigger("film strip", "film-strip");
  bind(coined.hooks, coinedTrigger, {
    id: "film-strip",
    forms: ["film strip"],
    definition: "The Light Table's run of frames.",
    coined: true,
  });

  coinedTrigger.click();

  const note = popup(coined.body).children.find((child) =>
    child.classList.contains("glossary-popup-coined")
  );
  assert.ok(note, "a coined term must disclose that the app does not label it");
  assert.equal(
    note.textContent,
    "Our word for this. The app does not label it on screen."
  );

  const plain = loadApp();
  const plainTrigger = glossaryTrigger("Normal Mode");
  bind(plain.hooks, plainTrigger, {
    id: "normal-mode",
    forms: ["Normal Mode"],
    definition: "The exception.",
  });

  plainTrigger.click();

  assert.equal(
    popup(plain.body).children.find((child) =>
      child.classList.contains("glossary-popup-coined")
    ),
    undefined
  );
});

test("nested Review Comment controls and icon labels never enter accessible names", () => {
  const { body, hooks } = loadApp();
  const trigger = glossaryTrigger("Normal Mode");
  bind(hooks, trigger, {
    id: "normal-mode",
    forms: ["Normal Mode"],
    definition: "The exception.",
  });
  const icon = new Element("svg");
  icon.setAttribute("aria-label", "Mode icon");
  trigger.insertBefore(icon, trigger.firstChild);
  const comment = new Element("button", "Comment");
  comment.setAttribute("aria-label", "Comment on this block");
  trigger.appendChild(comment);

  trigger.click();

  assert.equal(trigger.textContent, "Normal ModeComment");
  assert.equal(popup(body).children[0].textContent, "Normal Mode");
  assert.equal(trigger.getAttribute("aria-label"), "Normal Mode definition");
  assert.equal(popup(body).getAttribute("aria-label"), "Normal Mode definition");
});

test("singular, plural, and casing use the actual clicked glossary form", () => {
  ["Click", "Clicks", "photographers", "Photographer"].forEach((label) => {
    const { body, hooks } = loadApp();
    const id = label.toLowerCase().startsWith("click") ? "click" : "photographer";
    const trigger = glossaryTrigger(label, id);
    bind(hooks, trigger, {
      id,
      forms:
        id === "click"
          ? ["Clicks", "Click"]
          : ["photographers", "Photographer", "photographer"],
      definition: "Definition.",
    });
    trigger.click();
    assert.equal(popup(body).children[0].textContent, label);
  });
});

test("repeated binding and Review toggles do not corrupt the stored label", () => {
  const { body, hooks } = loadApp();
  const trigger = glossaryTrigger("Normal Mode");
  const term = {
    id: "normal-mode",
    forms: ["Normal Mode"],
    definition: "The exception.",
  };
  bind(hooks, trigger, term);
  trigger.appendChild(new Element("button", "Comment"));
  hooks.bindGlossary({ querySelectorAll: () => [trigger] });
  trigger.click();
  trigger.click();
  trigger.classList.remove("is-open");
  trigger.setAttribute("aria-expanded", "false");
  trigger.childNodes[0].nodeValue = "Changed by controls";
  hooks.bindGlossary({ querySelectorAll: () => [trigger] });
  trigger.click();

  assert.equal(trigger.getAttribute("data-glossary-label"), "Normal Mode");
  assert.equal(popup(body).children[0].textContent, "Normal Mode");
});

test("missing or malformed glossary data fails without creating a popup", () => {
  const { body, hooks } = loadApp();
  const unknown = glossaryTrigger("Unknown", "missing");
  hooks.indexGlossary({ glossary: [] });
  hooks.bindGlossary({ querySelectorAll: () => [unknown] });
  assert.equal(unknown.getAttribute("role"), null);
  assert.equal(unknown.getAttribute("tabindex"), null);
  assert.equal(unknown.listeners.click, undefined);

  const malformed = glossaryTrigger("", "normal-mode");
  malformed.appendChild(new Element("button", "Comment"));
  bind(hooks, malformed, {
    id: "normal-mode",
    forms: ["Normal Mode"],
    definition: "The exception.",
  });
  hooks.openGlossaryPopup(malformed, {
    forms: ["Normal Mode"],
    definition: "The exception.",
  });
  assert.equal(popup(body), undefined);
});
