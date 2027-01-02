import assert from "node:assert/strict";
import test from "node:test";
import { normaliseLink } from "./pendingLink.js";

test("a bare domain becomes an https URL", () => {
  assert.equal(normaliseLink("shop.example/product"), "https://shop.example/product");
});

test("an existing scheme is kept", () => {
  assert.equal(normaliseLink("http://shop.example/item"), "http://shop.example/item");
});

test("surrounding spaces are ignored", () => {
  assert.equal(normaliseLink("  https://shop.example/x  "), "https://shop.example/x");
});

test("text without a domain is refused", () => {
  assert.equal(normaliseLink("not a link"), "");
  assert.equal(normaliseLink("localhost:8000"), "");
  assert.equal(normaliseLink(""), "");
});

test("non-http schemes are refused", () => {
  assert.equal(normaliseLink("javascript:alert(1)"), "");
  assert.equal(normaliseLink("ftp://shop.example/file"), "");
});
