import { BadgeCheck } from "lucide-react";
import { Field, SectionTitle, SelectField } from "./ui.jsx";

const booleanOptions = [
  ["", "Not supplied"],
  ["true", "Yes"],
  ["false", "No"],
];

export default function ShopSignals({ values, onChange }) {
  const booleanSignals = [
    ["shop_card_payment", "Card payment available"],
    ["shop_refund_payment", "Refund or money back available"],
    ["shop_cash_on_delivery", "Cash on delivery available"],
    ["shop_crypto_payment", "Cryptocurrency accepted"],
    ["shop_has_logo", "Logo found"],
    ["shop_has_trustpilot", "Trustpilot profile found"],
    ["shop_has_sitejabber", "SiteJabber profile found"],
    ["shop_in_tranco", "Listed in Tranco"],
  ];
  return (
    <section className="card card-pad">
      <SectionTitle
        title="Observed shop signals"
        description="Optional details you have verified. Leave unknown values blank; TRUSTLENS does not fetch website content."
      />
      <div className="grid gap-5 sm:grid-cols-2">
        {booleanSignals.map(([key, label]) => (
          <SelectField key={key} label={label} value={values[key]} onChange={(event) => onChange(key, event.target.value)}>
            {booleanOptions.map(([option, text]) => <option key={option} value={option}>{text}</option>)}
          </SelectField>
        ))}
        <SelectField label="Contact email type" value={values.shop_contact_email_type} onChange={(event) => onChange("shop_contact_email_type", event.target.value)}>
          {[["", "Not supplied"], ["0", "No email found"], ["1", "Free email provider"], ["2", "Domain email"], ["3", "Other"]].map(([option, text]) => <option key={option} value={option}>{text}</option>)}
        </SelectField>
        <SelectField label="Domain age signal" value={values.shop_domain_age_signal} onChange={(event) => onChange("shop_domain_age_signal", event.target.value)}>
          {[["", "Not supplied"], ["0", "Older domain"], ["1", "Young domain"], ["2", "Hidden"]].map(([option, text]) => <option key={option} value={option}>{text}</option>)}
        </SelectField>
        <Field label="Trustpilot score (0–5)" type="number" min="0" max="5" step="0.1" value={values.shop_trustpilot_score} onChange={(event) => onChange("shop_trustpilot_score", event.target.value)} />
        <Field label="Tranco rank" type="number" min="1" step="1" value={values.shop_tranco_rank} onChange={(event) => onChange("shop_tranco_rank", event.target.value)} />
        <Field label="SSL issuer" maxLength="200" value={values.shop_ssl_issuer} onChange={(event) => onChange("shop_ssl_issuer", event.target.value)} />
        <Field label="SSL organization" maxLength="200" value={values.shop_ssl_organization} onChange={(event) => onChange("shop_ssl_organization", event.target.value)} />
        <Field label="SSL organization code (1–11)" type="number" min="1" max="11" step="1" value={values.shop_ssl_org_id} onChange={(event) => onChange("shop_ssl_org_id", event.target.value)} />
      </div>
    </section>
  );
}
