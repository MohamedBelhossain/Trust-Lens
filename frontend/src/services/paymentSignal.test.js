import assert from "node:assert/strict";
import test from "node:test";
import { assessPaymentSignals, paymentCheckLevel } from "./paymentSignal.js";

test("no card payment but crypto accepted is a stop sign", () => {
  const payment = assessPaymentSignals({ shop_card_payment: false, shop_crypto_payment: true });
  assert.equal(payment.level, "stop");
  assert.match(payment.headline, /Don't pay/);
  assert.equal(paymentCheckLevel(payment), "HIGH");
});

test("cash on delivery softens the no-card warning", () => {
  const payment = assessPaymentSignals({
    shop_card_payment: false,
    shop_crypto_payment: true,
    shop_cash_on_delivery: true,
  });
  assert.equal(payment.level, "caution");
  assert.match(payment.detail, /in your hands/);
});

test("no card payment on its own is a caution, not a verdict", () => {
  const payment = assessPaymentSignals({ shop_card_payment: false });
  assert.equal(payment.level, "caution");
  assert.equal(paymentCheckLevel(payment), "MEDIUM");
});

test("crypto with unconfirmed card payment is a caution", () => {
  const payment = assessPaymentSignals({ shop_crypto_payment: true });
  assert.equal(payment.level, "caution");
  assert.match(payment.detail, /cannot be reversed/);
});

test("card payment available is fine, and preferred over crypto", () => {
  const payment = assessPaymentSignals({ shop_card_payment: true, shop_crypto_payment: true });
  assert.equal(payment.level, "ok");
  assert.match(payment.detail, /Choose the card over crypto/);
  assert.equal(paymentCheckLevel(payment), "LOW");
});

test("missing refund option is noted when card payment exists", () => {
  const payment = assessPaymentSignals({ shop_card_payment: true, shop_refund_payment: false });
  assert.equal(payment.level, "ok");
  assert.match(payment.detail, /No refund/);
});

test("nothing observed stays unknown, never a clean result", () => {
  for (const input of [{}, null, undefined, { shop_card_payment: "" }]) {
    const payment = assessPaymentSignals(input);
    assert.equal(payment.level, "unknown");
    assert.equal(paymentCheckLevel(payment), "UNKNOWN");
  }
});

test("string booleans from form data are understood", () => {
  const payment = assessPaymentSignals({ shop_card_payment: "false", shop_crypto_payment: "true" });
  assert.equal(payment.level, "stop");
});
