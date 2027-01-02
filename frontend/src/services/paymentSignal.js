/**
 * What the observed payment options mean for a shopper, in plain words.
 *
 * Consumer guidance (FTC / NCSC, echoed in 2026 fake-shop checklists) treats
 * the payment method as the strongest single stop sign: no honest shop
 * insists on crypto, wire transfer or gift cards, because that money is
 * almost impossible to get back, while a card payment can be disputed if
 * the goods never arrive. Cash on delivery is different again — common and
 * legitimate in markets like Morocco — as long as nothing is paid in advance.
 *
 * Input is the observed shop-signals object (booleans may arrive as
 * "true"/"false" strings). Missing values stay unknown; nothing is guessed.
 */

function observed(value) {
  if (value === true || value === "true") return true;
  if (value === false || value === "false") return false;
  return undefined;
}

export function assessPaymentSignals(signals) {
  const source = signals && typeof signals === "object" ? signals : {};
  const card = observed(source.shop_card_payment);
  const crypto = observed(source.shop_crypto_payment);
  const cashOnDelivery = observed(source.shop_cash_on_delivery);
  const refund = observed(source.shop_refund_payment);

  if (card === false && crypto === true && cashOnDelivery !== true) {
    return {
      level: "stop",
      headline: "Don't pay: this shop takes no card payment but accepts crypto, and money sent that way is almost impossible to get back.",
      detail: "A checkout that steers you away from card payment towards crypto, a wire transfer or gift cards is the classic fake-shop pattern. Close the tab unless you can pay in a way you can dispute.",
    };
  }

  if (card === false && cashOnDelivery === true) {
    return {
      level: "caution",
      headline: "No card payment, but cash on delivery was observed.",
      detail: "Pay only when the goods are in your hands and you have checked them. Refuse any request to pay part of the price in advance by transfer or crypto.",
    };
  }

  if (card === false) {
    return {
      level: "caution",
      headline: "No card payment was observed at this shop.",
      detail: "Without a card option you lose the ability to dispute the charge if nothing arrives. Ask how payment works, and walk away from wire transfer, gift cards or crypto.",
    };
  }

  if (crypto === true && card !== true) {
    return {
      level: "caution",
      headline: "Crypto payment is accepted, and card payment was not confirmed.",
      detail: "Check whether you can pay by card instead. Never pay an unfamiliar shop in crypto: the payment cannot be reversed if the goods never come.",
    };
  }

  if (card === true) {
    return {
      level: "ok",
      headline: "Card payment is available.",
      detail: [
        crypto === true
          ? "Choose the card over crypto: a card charge can be disputed, a crypto payment cannot be taken back."
          : "Paying by card keeps a dispute route open if the goods never arrive.",
        refund === false ? "No refund or money-back option was observed, so check the return terms before ordering." : "",
      ].filter(Boolean).join(" "),
    };
  }

  if (cashOnDelivery === true) {
    return {
      level: "ok",
      headline: "Cash on delivery was observed.",
      detail: "You pay when the goods arrive, so check them before handing over the money and refuse any advance-payment request.",
    };
  }

  return {
    level: "unknown",
    headline: "Payment options were not checked.",
    detail: "Before paying, confirm the shop accepts card payment. A shop that only takes wire transfer, gift cards or crypto is a stop sign.",
  };
}

/** Map onto the report's HIGH / MEDIUM / LOW / UNKNOWN check levels. */
export function paymentCheckLevel(payment) {
  if (payment?.level === "stop") return "HIGH";
  if (payment?.level === "caution") return "MEDIUM";
  if (payment?.level === "ok") return "LOW";
  return "UNKNOWN";
}
