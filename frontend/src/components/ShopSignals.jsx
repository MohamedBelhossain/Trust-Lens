import { BadgeCheck } from "lucide-react";
import { Field, SectionTitle, SelectField } from "./ui.jsx";

const booleanOptions = [
  ["", "Not supplied"],
  ["true", "Yes"],
  ["false", "No"],
];

export default function ShopSignals({ values, onChange }) {
  const booleanSignals = [
    ["shop_card_payment", "Card payment available", "Card payment is the option that lets you dispute the charge if goods never arrive."],
    ["shop_refund_payment", "Refund or money back available"],
    ["shop_cash_on_delivery", "Cash on delivery available"],
    ["shop_crypto_payment", "Cryptocurrency accepted", "Crypto payments are almost impossible to reverse. Note it especially if the shop pushes crypto instead of card."],
    ["shop_has_logo", "Logo found"],
    ["shop_has_trustpilot", "Trustpilot profile found"],
    ["shop_has_sitejabber", "SiteJabber profile found"],
    ["shop_in_tranco", "Listed among popular websites (Tranco)"],
  ];
  return (
    <section className="card card-pad">
      <SectionTitle
        title="Observed shop signals"
        description="Optional details you have verified. Leave unknown values blank; TRUSTLENS does not fetch website content."
      />
      <div className="grid gap-5 sm:grid-cols-2">
        {booleanSignals.map(([key, label, hint]) => (
          <SelectField key={key} label={label} hint={hint} value={values[key]} onChange={(event) => onChange(key, event.target.value)}>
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
        <Field label="Popularity rank (Tranco)" hint="Lower means a more visited website. Leave blank if unknown." type="number" min="1" step="1" value={values.shop_tranco_rank} onChange={(event) => onChange("shop_tranco_rank", event.target.value)} />
        <Field label="Certificate issuer (SSL)" hint="Who issued the site's security certificate. A certificate alone does not make a shop honest." maxLength="200" value={values.shop_ssl_issuer} onChange={(event) => onChange("shop_ssl_issuer", event.target.value)} />
        <Field label="Certificate organization (SSL)" maxLength="200" value={values.shop_ssl_organization} onChange={(event) => onChange("shop_ssl_organization", event.target.value)} />
        <Field label="Certificate organization code (1–11)" hint="Analyst code from the dataset. Most shoppers can leave this blank." type="number" min="1" max="11" step="1" value={values.shop_ssl_org_id} onChange={(event) => onChange("shop_ssl_org_id", event.target.value)} />
      </div>
    </section>
  );
}
