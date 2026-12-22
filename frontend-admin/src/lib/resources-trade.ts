// Screens after the order: UI-AGR, UI-LOT, UI-QLT, UI-LOG, UI-PAY, UI-RAT, UI-ALT and UI-GOV (SRS M09 to M16).
import { humanize, localDay } from "@/lib/format";
import { telegramData } from "@/lib/telegram";
import { MY_LISTINGS, MY_ORDERS, MY_SEASONS, NOTE, opts, ORGS, REASON, status, type Ctx, type Field, type Ref, type Resource, type Row } from "@/lib/resource-kit";

const FINAL_ORDER = ["COMPLETED", "CANCELLED"];
const ANY_ORDER: Ref = { path: "/orders", label: (r) => `${r.doc_no}, ${r.quantity} kg, ${r.buyer_label ?? ""}`, keep: (r) => !FINAL_ORDER.includes(r.status) };
const AGREEMENTS = (...states: string[]): Ref => ({ path: "/agreements", label: (r) => `${r.doc_no}, ${r.quantity} kg`, keep: (r) => states.includes(r.status) });
const MY_LOTS: Ref = { path: "/lots", label: (r) => `${r.lot_code}, ${r.grade}, ${r.measured} kg`, keep: (r) => r.is_mine };
const ORDER_LOTS: Ref = { path: "/workspace/to-inspect", label: (r) => `${r.lot_label}, ${r.order_label}, ${r.quantity} kg` };
const OPEN_SHIPMENTS = (...states: string[]): Ref => ({ path: "/shipments", label: (r) => `${r.doc_no}, ${r.order_label}`, keep: (r) => states.includes(r.status) });
const INTENTS: Ref = { path: "/intents", params: { status: "PENDING" }, label: (r) => `${r.doc_no}, ${r.amount} ${r.currency}`, keep: (r) => !r.overdue };
const CARRIERS: Ref = { path: "/workspace/carriers", label: (r) => r.name_en };
const REPORTS: Ref = { path: "/reports", label: (r) => `${r.title}, ${String(r.cutoff).slice(0, 10)}` };

const finance = (c: Ctx) => ["SUPER_ADMIN", "FINANCE_OFFICER"].includes(c.roleCode);
const operator = (r: Row, c: Ctx) => r.is_carrier || c.roleCode === "DISPATCHER" || c.roleCode === "SUPER_ADMIN" || (r.my_side === "SELLER" && r.mode !== "CARRIER") || (r.my_side === "BUYER" && r.mode === "PICKUP");
const trader = (c: Ctx) => !!c.orgId && !c.staff;

const CLAUSES: Field[] = [
  { name: "tolerance_pct", label: "Weight tolerance (%)", type: "number" },
  { name: "location", label: "Delivery place" },
  { name: "criteria", label: "Quality criteria", type: "criteria", hint: "One per line, for example Size: at least 300 g" },
  { name: "inspection_method", label: "How quality is checked", type: "textarea" },
  { name: "shortfall_remedy", label: "If the harvest falls short", type: "textarea" },
  { name: "cancellation", label: "Cancellation rule", type: "textarea" },
  { name: "notes", label: "Note", type: "textarea" },
];
const DEPOSIT: Field = { name: "deposit_rate", label: "Deposit (0 to 1)", type: "number", default: "0.2", hint: "0.2 asks for 20% before the harvest" };
const WINDOW: Field[] = [
  { name: "window_start", label: "Delivery from", type: "datetime", required: true },
  { name: "window_end", label: "Delivery to", type: "datetime", required: true },
  { name: "qty", label: "Quantity (kg)", type: "number", required: true },
  { name: "destination", label: "Delivery place" },
];
const READING: Field[] = [
  { name: "gross", label: "Gross (kg)", type: "number", required: true },
  { name: "tare", label: "Tare (kg)", type: "number", required: true, default: "0" },
  { name: "device_ref", label: "Scale", required: true, default: "MANUAL" },
];
const FINDING: Field[] = [
  { name: "observed", label: "What was observed", required: true },
  { name: "unit", label: "Unit" },
  { name: "outcome", label: "Result", type: "select", options: opts("PASS", "FAIL"), required: true, default: "PASS" },
  { name: "photo_ref", label: "Photo", type: "evidence" },
];
const GOODS_BACK: Field[] = [
  { name: "disposition", label: "Refused goods are", type: "select", options: [{ value: "RETURN", label: "Returned to the farm" }, { value: "DISPOSE", label: "Disposed of" }], show: (v) => Number(v.rejected) > 0 },
  { name: "disposition_ref", label: "Return or disposal record", show: (v) => Number(v.rejected) > 0 },
];
const SPLIT: Field[] = [
  { name: "accepted", label: "Accepted (kg)", type: "number", required: true },
  { name: "rejected", label: "Rejected (kg)", type: "number", default: "0" },
  { name: "pending", label: "Undecided (kg)", type: "number", default: "0" },
  REASON,
  ...GOODS_BACK,
];
const ROUTE: Field[] = [
  { name: "carrier_id", label: "Driver", type: "ref", ref: CARRIERS, show: (v) => v.mode !== "PICKUP" },
  { name: "origin_ref", label: "Collect at", hint: "Leave empty for the farm's public area" },
  { name: "destination_ref", label: "Deliver to" },
  { name: "collect_from", label: "Collect from", type: "datetime" },
  { name: "collect_to", label: "Collect until", type: "datetime" },
  { name: "fee", label: "Transport fee", type: "number", default: "0" },
];
const CHARGES: Field[] = [
  { name: "freight", label: "Freight", type: "number", hint: "Leave empty to use the fees of the delivered shipments" },
  { name: "tax", label: "Tax", type: "number" },
];
const STARS: Field = { name: "stars", label: "Stars", type: "select", options: ["5", "4", "3", "2", "1"].map((v) => ({ value: v, label: v })), required: true };
const FORMAT: Field = { name: "format", label: "Format", type: "select", options: ["CSV", "XLSX", "PDF"].map((v) => ({ value: v, label: v })), required: true, default: "CSV" };
const LOCALE: Field = { name: "locale", label: "Language", type: "select", options: [{ value: "km", label: "Khmer" }, { value: "en", label: "English" }], default: "km", required: true };
const LINK_PURPOSE: Field = { name: "purpose", label: "What the link allows", type: "select", options: [{ value: "VIEW_TERMS", label: "Read the terms" }, { value: "ACCEPT_TERMS", label: "Read and accept the terms" }], default: "VIEW_TERMS", required: true };

export const TRADE: Record<string, Resource> = {
  // ------------------------------------------------ M09 agreements
  "agr/agreements": {
    title: "Agreements", purpose: "The signed terms of a farm purchase: quality, price, delivery and remedies.", api: "/agreements", module: "agreements", search: true, name: (r) => `${r.doc_no} / ${r.revision}`,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "order_label", label: "Order" }, { key: "seller_label", label: "Seller" }, { key: "buyer_label", label: "Buyer" }, { key: "quantity", label: "Quantity", type: "kg" }, { key: "expected_value", label: "Expected value", type: "money", sort: true }, { key: "deposit_amount", label: "Deposit", type: "money", detail: true }, { key: "deposit_received", label: "Deposit received", type: "money", detail: true }, { key: "revision", label: "Revision", type: "number", detail: true }, { key: "seller_accepted", label: "Seller signed", type: "bool" }, { key: "buyer_accepted", label: "Buyer signed", type: "bool" }, { key: "expires_at", label: "Deposit due", type: "datetime", detail: true }, { key: "cancel_reason", label: "Cancellation reason", detail: true }, { key: "cancel_refund", label: "Refund on cancellation", type: "money", detail: true }, { key: "terms", label: "Terms", type: "terms", detail: true }, { key: "digest", label: "Document digest", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("DRAFT", "SUBMITTED", "SIGNED", "ACTIVE", "FULFILLED", "CANCELLED", "EXPIRED")],
    create: { label: "New agreement", when: trader, fields: [{ name: "order_id", label: "Order", type: "ref", ref: { ...MY_ORDERS, keep: (r) => !!r.my_side && ["PLACED", "CONFIRMED"].includes(r.status) }, required: true }, DEPOSIT, ...CLAUSES.map((f) => ({ ...f, hint: f.hint ?? "Leave empty for the standard text" }))] },
    actions: [
      { key: "submit", label: "Send for signature", path: "/agreements/{id}/submit", when: (r) => !!r.my_side && r.status === "DRAFT" },
      { key: "sign", label: "Sign the agreement", path: "/acceptances/record", fixed: (r) => ({ agreement_id: r.id, digest: r.digest }), when: (r) => !!r.my_side && r.status === "SUBMITTED" && !r.accepted_by_me, note: "You sign exactly this revision. Check quantity, price, dates and quality first.", fields: [{ name: "method", label: "How it was signed", type: "select", options: [{ value: "IN_APP", label: "Here in the app" }, { value: "PAPER", label: "On paper" }], default: "IN_APP", required: true }, { ...LOCALE, name: "language", label: "Language you read it in" }, { name: "evidence_ref", label: "Scan of the signed paper", type: "evidence", show: (v) => v.method === "PAPER" }], then: (_, r) => `/agr/agreements?open=${r.id}` },
      { key: "edit", label: "Edit terms", perm: "update", path: "/agreements/{id}", edit: true, tone: "outline", when: (r) => r.my_side === "SELLER" && ["DRAFT", "SUBMITTED"].includes(r.status), note: "Changing sent terms makes a new revision, and both sides sign again.", fields: [{ ...DEPOSIT, default: undefined }, ...CLAUSES] },
      { key: "activate", label: "Check the deposit", path: "/agreements/{id}/activate", tone: "outline", when: (r) => !!r.my_side && r.status === "SIGNED" },
      { key: "cancel", label: "Request cancellation", path: "/agreements/{id}/cancel", tone: "danger", when: (r) => !!r.my_side && r.status === "ACTIVE" && !r.cancel_requested_by, note: "Nothing changes until the other side confirms.", fields: [REASON, { name: "refund", label: "Refund to the buyer", type: "number", hint: "Leave empty to refund the whole unused deposit" }, { name: "evidence_ref", label: "Evidence", type: "evidence" }] },
      { key: "confirm-cancel", label: "Confirm cancellation", path: "/agreements/{id}/cancel", tone: "danger", when: (r) => !!r.my_side && r.status === "ACTIVE" && !!r.cancel_requested_by && !r.cancel_requested_by_me, fields: [REASON] },
    ],
    links: [
      { label: "Agreement (PDF)", href: (r) => `/agreements/${r.id}/document`, download: "agreement.pdf" },
      { label: "Pay the deposit", href: (r) => `/pay/intents?create=1&order_id=${r.order_id}&purpose=DEPOSIT`, when: (r) => r.my_side === "BUYER" && r.status === "SIGNED", module: "settlement", perm: "manage" },
      { label: "Propose a change", href: (r) => `/agr/amendments?create=1&agreement_id=${r.id}`, when: (r) => !!r.my_side && ["SIGNED", "ACTIVE"].includes(r.status), perm: "create" },
      { label: "Installments", href: (r) => `/agr/schedules?agreement_id=${r.id}` },
      { label: "Agreement history", href: (r) => `/agr/workspace?id=${r.id}` },
      { label: "Order", href: (r) => `/res/orders?open=${r.order_id}`, module: "orders" },
    ],
  },
  "agr/acceptances": {
    title: "Acceptances", purpose: "Who signed which revision, when and in which language.", api: "/acceptances", module: "agreements", noHistory: true, name: (r) => `${r.agreement_label} · ${r.party_label}`,
    cols: [{ key: "agreement_label", label: "Agreement" }, { key: "revision", label: "Revision", type: "number" }, { key: "party_label", label: "Organization" }, { key: "actor_label", label: "Signed by" }, { key: "method", label: "Method", type: "code" }, { key: "language", label: "Language" }, { key: "accepted_at", label: "Signed at", type: "datetime", sort: true }, { key: "evidence_ref", label: "Evidence", type: "evidence", detail: true }, { key: "digest", label: "Document digest", detail: true }, { key: "withdraw_reason", label: "Withdrawal reason", detail: true }, { key: "state", label: "Status", type: "status" }],
    actions: [{ key: "withdraw", label: "Withdraw signature", path: "/acceptances/{id}/withdraw", tone: "danger", fields: [REASON], when: (r) => r.is_mine && r.state === "CURRENT", note: "This works only until the other side has signed too." }],
    links: [{ label: "Agreement", href: (r) => `/agr/agreements?open=${r.agreement_id}` }],
  },
  "agr/amendments": {
    title: "Amendments", purpose: "Proposed changes to a signed agreement, with their effect on delivery and money.", api: "/amendments", module: "agreements", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "agreement_label", label: "Agreement" }, { key: "reason", label: "Reason" }, { key: "quantity_change", label: "Quantity change", type: "kg" }, { key: "value_change", label: "Value change", type: "money" }, { key: "proposed_at", label: "Proposed", type: "datetime", sort: true }, { key: "decision_at", label: "Answered", type: "datetime", detail: true }, { key: "decision_note", label: "Answer", detail: true }, { key: "effects", label: "Changes", type: "changes", detail: true }, { key: "my_turn", label: "Your turn", type: "bool" }, { key: "status", label: "Status", type: "status" }],
    filters: [status("DRAFT", "SUBMITTED", "APPROVED", "DECLINED")],
    create: { label: "Propose a change", when: trader, fields: [{ name: "agreement_id", label: "Agreement", type: "ref", ref: AGREEMENTS("SIGNED", "ACTIVE"), required: true }, { name: "quantity", to: "new_terms.quantity", label: "New quantity (kg)", type: "number" }, { name: "unit_price", to: "new_terms.unit_price", label: "New price per kg", type: "number" }, { name: "deliver_from", to: "new_terms.deliver_from", label: "Deliver from", type: "date" }, { name: "deliver_to", to: "new_terms.deliver_to", label: "Deliver to", type: "date" }, { name: "location", to: "new_terms.location", label: "Delivery place" }, REASON] },
    actions: [
      { key: "submit", label: "Send proposal", path: "/amendments/{id}/submit", when: (r) => r.is_mine && r.status === "DRAFT", note: "Sending it counts as your consent to these terms." },
      { key: "approve", label: "Approve change", path: "/amendments/{id}/approve", when: (r) => r.my_turn, note: "The agreement changes to exactly these terms." },
      { key: "decline", label: "Decline", path: "/amendments/{id}/decline", tone: "danger", fields: [REASON], when: (r) => r.my_turn || (r.is_mine && r.status === "SUBMITTED") },
    ],
    links: [{ label: "Agreement", href: (r) => `/agr/agreements?open=${r.agreement_id}` }],
  },
  "agr/schedules": {
    title: "Installments", purpose: "Delivery of one agreement in several parts.", api: "/schedules", module: "agreements", name: (r) => `${r.agreement_label} · ${r.qty} kg`,
    cols: [{ key: "agreement_label", label: "Agreement" }, { key: "window_start", label: "Delivery from", type: "datetime", sort: true }, { key: "window_end", label: "Delivery to", type: "datetime" }, { key: "qty", label: "Quantity", type: "kg" }, { key: "grade", label: "Grade" }, { key: "destination", label: "Delivery place" }, { key: "revision", label: "Revision", type: "number", detail: true }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Plan installment", when: trader, fields: [{ name: "agreement_id", label: "Agreement", type: "ref", ref: AGREEMENTS("SIGNED", "ACTIVE"), required: true }, ...WINDOW] },
    actions: [
      { key: "schedule", label: "Confirm installment", path: "/schedules/{id}/schedule", when: (r, c) => trader(c) && r.state === "DRAFT" },
      { key: "revise", label: "Revise", path: "/schedules/{id}/revise", tone: "outline", when: (r, c) => trader(c) && r.state === "SCHEDULED", fields: [...WINDOW.map((f) => ({ ...f, required: false, hint: "Leave empty to keep it" })), REASON] },
    ],
    links: [{ label: "Agreement", href: (r) => `/agr/agreements?open=${r.agreement_id}` }, { label: "Shipments", href: (r) => `/log/shipments?schedule_id=${r.id}`, module: "logistics" }],
  },
  // ------------------------------------------------ M10 lots
  "lot/lots": {
    title: "Harvest lots", purpose: "Picked and weighed produce, one code per lot.", api: "/lots", module: "lots", search: true, name: (r) => r.lot_code,
    cols: [{ key: "lot_code", label: "Lot", sort: true }, { key: "season_label", label: "Season" }, { key: "harvest_on", label: "Picked on", type: "date", sort: true }, { key: "grade", label: "Grade" }, { key: "badges", label: "Certificates", type: "badges" }, { key: "gross", label: "Gross", type: "kg", detail: true }, { key: "tare", label: "Tare", type: "kg", detail: true }, { key: "measured", label: "Net", type: "kg" }, { key: "free", label: "Free", type: "kg" }, { key: "at_farm", label: "At the farm", type: "kg", detail: true }, { key: "in_transit", label: "On the road", type: "kg", detail: true }, { key: "with_buyer", label: "With the buyer", type: "kg", detail: true }, { key: "parent_label", label: "Split from", detail: true }, { key: "qr_ref", label: "Label code", detail: true }, { key: "location", label: "Stored at" }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Register lot", path: "/lots/register", perm: "manage", when: (c) => c.canSell, fields: [{ name: "season_id", label: "Season", type: "ref", ref: MY_SEASONS, required: true }, { name: "harvest_on", label: "Picked on", type: "date", required: true, default: () => localDay() }, { name: "grade", label: "Grade", required: true, default: "A" }, ...READING, { name: "location", label: "Stored at", required: true }] },
    actions: [
      { key: "release", label: "Release for sale", path: "/lots/{id}/release", when: (r) => r.state === "REGISTERED" && r.is_mine },
      { key: "loss", label: "Record loss or sample", path: "/movements/record", fixed: (r) => ({ lot_id: r.id }), tone: "outline", when: (r) => r.is_mine && Number(r.at_farm) > 0, fields: [{ name: "reason", label: "Reason", type: "select", options: opts("LOSS", "SAMPLE", "DISPOSAL"), required: true }, { name: "quantity", label: "Quantity (kg)", type: "number", required: true }, { ...NOTE, required: true }], then: (_, r) => `/lot/lots?open=${r.id}` },
    ],
    links: [{ label: "Trace this lot", href: (r) => `/lot/workspace?id=${r.id}` }, { label: "Weighings", href: (r) => `/lot/weighings?lot_id=${r.id}` }, { label: "Movements", href: (r) => `/lot/movements?lot_id=${r.id}` }, { label: "Split into packages", href: (r) => `/lot/lot-links?create=1&parent_id=${r.id}`, when: (r) => r.is_mine && Number(r.free) > 0, perm: "create" }],
  },
  "lot/weighings": {
    title: "Weighings", purpose: "Gross less tare gives the net weight. Corrections keep the first reading.", api: "/weighings", module: "lots", noHistory: true, search: true, name: (r) => `${r.lot_label} · ${r.net} kg`,
    cols: [{ key: "lot_label", label: "Lot" }, { key: "gross", label: "Gross", type: "kg" }, { key: "tare", label: "Tare", type: "kg" }, { key: "net", label: "Net", type: "kg", sort: true }, { key: "entered_unit", label: "Unit", detail: true }, { key: "device_ref", label: "Scale" }, { key: "measured_at", label: "Weighed at", type: "datetime", sort: true }, { key: "purpose", label: "Purpose", type: "code" }, { key: "variance", label: "Difference to stock", type: "kg", detail: true }, { key: "reason", label: "Reason", detail: true }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Record check weighing", path: "/weighings/record", perm: "manage", fields: [{ name: "lot_id", label: "Lot", type: "ref", ref: { path: "/lots", label: MY_LOTS.label }, required: true }, ...READING, { name: "unit", label: "Unit", type: "select", options: [{ value: "kg", label: "kg" }, { value: "tonne", label: "tonne" }], default: "kg", required: true }] },
    actions: [{ key: "correct", label: "Correct weight", path: "/weighings/{id}/correct", tone: "outline", when: (r) => r.is_mine && r.state === "CURRENT" && r.purpose === "STOCK", fields: [...READING, REASON], then: (res) => `/lot/weighings?open=${res.id}` }],
    links: [{ label: "Weighing ticket (PDF)", href: (r) => `/weighings/${r.id}/ticket`, download: "ticket.pdf" }, { label: "Lot", href: (r) => `/lot/lots?open=${r.lot_id}` }],
  },
  "lot/movements": {
    title: "Movements", purpose: "Every kilogram in and out of a lot. Entries are never changed, only reversed.", api: "/movements", module: "lots", noHistory: true, name: (r) => `${r.lot_label} · ${r.delta} kg`,
    cols: [{ key: "at_time", label: "Time", type: "datetime", sort: true }, { key: "lot_label", label: "Lot" }, { key: "delta", label: "Change", type: "kg" }, { key: "reason", label: "Reason", type: "code" }, { key: "custody", label: "Held by", type: "code" }, { key: "location", label: "Place" }, { key: "note", label: "Note", detail: true }, { key: "reversed", label: "Reversed", type: "bool" }],
    create: { label: "Record loss or sample", path: "/movements/record", perm: "manage", when: (c) => c.canSell, fields: [{ name: "lot_id", label: "Lot", type: "ref", ref: MY_LOTS, required: true }, { name: "reason", label: "Reason", type: "select", options: opts("LOSS", "SAMPLE", "DISPOSAL"), required: true }, { name: "quantity", label: "Quantity (kg)", type: "number", required: true }, { ...NOTE, required: true }] },
    actions: [{ key: "reverse", label: "Reverse entry", path: "/movements/{id}/reverse", tone: "danger", when: (r) => r.can_reverse, fields: [REASON], then: (_, r) => `/lot/movements?lot_id=${r.lot_id}` }],
    links: [{ label: "Lot", href: (r) => `/lot/lots?open=${r.lot_id}` }],
  },
  "lot/lot-links": {
    title: "Lot splits", purpose: "A lot divided into tagged packages. The weights always add up.", api: "/lot-links", module: "lots", name: (r) => `${r.parent_label} · ${r.quantity} kg`,
    cols: [{ key: "parent_label", label: "From lot" }, { key: "child_label", label: "New lot" }, { key: "quantity", label: "Quantity", type: "kg", sort: true }, { key: "event_ref", label: "Packing reference" }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Plan split", when: (c) => c.canSell, fields: [{ name: "parent_id", label: "From lot", type: "ref", ref: { ...MY_LOTS, keep: (r) => r.is_mine && Number(r.free) > 0 }, required: true }, { name: "quantity", label: "Quantity (kg)", type: "number", required: true }, { name: "event_ref", label: "Packing reference", required: true, default: "PACKING" }] },
    actions: [{ key: "split", label: "Split now", path: "/lot-links/{id}/split", when: (r) => r.is_mine && r.state === "DRAFT", note: "The new lot gets its own code." }],
    links: [{ label: "Trace this lot", href: (r) => `/lot/workspace?id=${r.child_id}`, when: (r) => !!r.child_id }, { label: "From lot", href: (r) => `/lot/lots?open=${r.parent_id}` }],
  },
  // ------------------------------------------------ M11 grading
  "qlt/inspections": {
    title: "Inspections", purpose: "Quality checks at arrival against the signed criteria.", api: "/inspections", module: "grading", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "order_label", label: "Order" }, { key: "lot_label", label: "Lot" }, { key: "inspector_label", label: "Inspector" }, { key: "presented", label: "Presented", type: "kg" }, { key: "accepted", label: "Accepted", type: "kg" }, { key: "rejected", label: "Rejected", type: "kg", detail: true }, { key: "pending", label: "Undecided", type: "kg", detail: true }, { key: "inspected_at", label: "Inspected", type: "datetime", sort: true }, { key: "scheme_rev", label: "Standard", detail: true }, { key: "criteria", label: "Quality criteria", type: "criteria", detail: true }, { key: "missing", label: "Still to check", type: "text-list", detail: true }, { key: "evidence_ref", label: "Evidence", type: "evidence", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("OPEN", "SUBMITTED", "FINALIZED")],
    create: { label: "Open inspection", path: "/inspections/open", perm: "manage", when: (c) => ["SUPER_ADMIN", "QUALITY_INSPECTOR"].includes(c.roleCode), fields: [{ name: "order_id", label: "Order", type: "ref", ref: { ...ANY_ORDER, keep: (r) => ["ALLOCATED", "DELIVERED", "DISPUTED"].includes(r.status) }, required: true }, { name: "lot_id", label: "Lot", type: "ref", ref: { ...ORDER_LOTS, value: "lot_id" }, required: true, hint: "Delivered lots that wait for an inspection" }] },
    actions: [{ key: "submit", label: "Finish checking", path: "/inspections/{id}/submit", when: (r) => r.is_mine && r.status === "OPEN" && !(r.missing ?? []).length, fields: [{ name: "evidence_ref", label: "Inspection sheet", type: "evidence" }, NOTE] }],
    links: [
      { label: "Record finding", href: (r) => `/qlt/findings?create=1&inspection_id=${r.id}${r.missing?.[0] ? `&criterion=${encodeURIComponent(r.missing[0])}` : ""}`, when: (r) => r.is_mine && r.status === "OPEN", perm: "manage" },
      { label: "Decide quantities", href: (r) => `/qlt/decisions?create=1&inspection_id=${r.id}`, when: (r) => r.is_mine && r.status === "SUBMITTED" && !r.decision_id, perm: "create" },
      { label: "Findings", href: (r) => `/qlt/findings?inspection_id=${r.id}` },
      { label: "Decision", href: (r) => `/qlt/decisions?inspection_id=${r.id}`, when: (r) => !!r.decision_id },
    ],
  },
  "qlt/findings": {
    title: "Findings", purpose: "One result per agreed criterion. Corrections keep the first entry.", api: "/findings", module: "grading", name: (r) => `${r.inspection_label} · ${r.criterion}`,
    cols: [{ key: "inspection_label", label: "Inspection" }, { key: "criterion", label: "Criterion", sort: true }, { key: "limit", label: "Agreed limit" }, { key: "observed", label: "What was observed" }, { key: "unit", label: "Unit", detail: true }, { key: "photo_ref", label: "Photo", type: "evidence", detail: true }, { key: "reason", label: "Reason", detail: true }, { key: "outcome", label: "Result", type: "status" }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Record finding", path: "/findings/record", perm: "manage", when: (c) => ["SUPER_ADMIN", "QUALITY_INSPECTOR"].includes(c.roleCode), fields: [{ name: "inspection_id", label: "Inspection", type: "ref", ref: { path: "/inspections", params: { status: "OPEN" }, label: (r) => `${r.doc_no}: ${(r.missing ?? []).join(", ")}` }, required: true }, { name: "criterion", label: "Criterion", required: true, hint: "Exactly as written in the agreement" }, ...FINDING] },
    actions: [{ key: "correct", label: "Correct finding", path: "/findings/{id}/correct", tone: "outline", when: (r) => r.is_mine && r.state === "CURRENT", fields: [...FINDING, REASON], then: (res) => `/qlt/findings?open=${res.id}` }],
    links: [{ label: "Inspection", href: (r) => `/qlt/inspections?open=${r.inspection_id}` }],
  },
  "qlt/decisions": {
    title: "Acceptance decisions", purpose: "Accepted, rejected and undecided weight. Together they equal the delivered net weight.", api: "/decisions", module: "grading", name: (r) => `${r.inspection_label} / ${r.revision}`,
    cols: [{ key: "inspection_label", label: "Inspection" }, { key: "order_label", label: "Order" }, { key: "lot_label", label: "Lot", detail: true }, { key: "presented", label: "Presented", type: "kg" }, { key: "accepted", label: "Accepted", type: "kg" }, { key: "rejected", label: "Rejected", type: "kg" }, { key: "pending", label: "Undecided", type: "kg" }, { key: "payable", label: "To be paid", type: "money" }, { key: "revision", label: "Revision", type: "number", detail: true }, { key: "reason", label: "Reason", detail: true }, { key: "disposition", label: "Refused goods are", type: "code", detail: true }, { key: "disposition_ref", label: "Return or disposal record", detail: true }, { key: "submitted_by_label", label: "Decided by", detail: true }, { key: "decided_at", label: "Final since", type: "datetime", sort: true, detail: true }, { key: "state", label: "Status", type: "status" }],
    filters: [{ name: "state", label: "Status", type: "select", options: opts("DRAFT", "SUBMITTED", "FINAL", "SUPERSEDED") }],
    create: { label: "Decide quantities", when: (c) => ["SUPER_ADMIN", "QUALITY_INSPECTOR"].includes(c.roleCode), fields: [{ name: "inspection_id", label: "Inspection", type: "ref", ref: { path: "/inspections", params: { status: "SUBMITTED" }, label: (r) => `${r.doc_no}, ${r.presented} kg`, keep: (r) => !r.decision_id }, required: true }, ...SPLIT] },
    actions: [
      { key: "submit", label: "Submit decision", path: "/decisions/{id}/submit", when: (r) => r.is_mine && r.state === "DRAFT" },
      { key: "edit", label: "Edit", perm: "update", path: "/decisions/{id}", edit: true, tone: "outline", when: (r) => r.is_mine && r.state === "DRAFT", fields: SPLIT },
      { key: "finalize", label: "Confirm decision", path: "/decisions/{id}/finalize", when: (r, c) => r.state === "SUBMITTED" && r.submitted_by !== c.userId && (c.reviewer || c.roleCode === "QUALITY_INSPECTOR" || r.buyer_id === c.orgId || (trader(c) && !c.canSell)), note: "Only the accepted weight will be paid." },
      { key: "dispute", label: "Open dispute", path: "/disputes/open", fixed: (r) => ({ decision_id: r.id }), tone: "danger", when: (r, c) => r.state === "FINAL" && Number(r.pending) > 0 && trader(c), fields: [{ name: "statement", label: "What you disagree with", type: "textarea", required: true }, { name: "evidence_ref", label: "Evidence", type: "evidence" }], then: (res) => `/qlt/disputes?open=${res.id}` },
    ],
    links: [{ label: "Inspection", href: (r) => `/qlt/inspections?open=${r.inspection_id}` }, { label: "Disputes", href: (r) => `/qlt/disputes?order_id=${r.order_id}` }],
  },
  "qlt/disputes": {
    title: "Disputes", purpose: "Undecided goods with their held value, settled by an independent reviewer.", api: "/disputes", module: "grading", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "order_label", label: "Order" }, { key: "owner_label", label: "Reviewer" }, { key: "quantity", label: "On hold", type: "kg" }, { key: "hold_amount", label: "Held value", type: "money", sort: true }, { key: "statement", label: "What is disputed", detail: true }, { key: "evidence_ref", label: "Evidence", type: "evidence", detail: true }, { key: "remedy", label: "Remedy", type: "code", detail: true }, { key: "resolution", label: "Outcome", detail: true }, { key: "resolution_ref", label: "Case record", detail: true }, { key: "resolved_at", label: "Settled", type: "datetime", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("OPEN", "REVIEWING", "RESOLVED")],
    actions: [
      { key: "review", label: "Start review", path: "/disputes/{id}/resolve", fixed: { action: "REVIEW" }, when: (r) => r.is_owner && r.status === "OPEN" },
      { key: "resolve", label: "Settle dispute", path: "/disputes/{id}/resolve", fixed: { action: "RESOLVE" }, when: (r) => r.is_owner && r.status !== "RESOLVED", fields: [{ name: "accepted", label: "Accepted of the disputed weight (kg)", type: "number", required: true, default: "0" }, { name: "remedy", label: "Refused goods are", type: "select", options: GOODS_BACK[0].options, hint: "Needed when some weight is refused" }, { name: "resolution", label: "Outcome", type: "textarea", required: true }, { name: "resolution_ref", label: "Case record", required: true }] },
    ],
    links: [{ label: "Decision", href: (r) => `/qlt/decisions?open=${r.decision_id}` }],
  },
  // ------------------------------------------------ M12 logistics
  "log/shipments": {
    title: "Shipments", purpose: "Buyer pickup, farmer delivery or a driver, from the farm to the buyer.", api: "/shipments", module: "logistics", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "order_label", label: "Order" }, { key: "mode", label: "Transport", type: "code" }, { key: "carrier_label", label: "Driver" }, { key: "quantity", label: "Loaded", type: "kg" }, { key: "origin_ref", label: "Collect at", detail: true }, { key: "destination_ref", label: "Deliver to" }, { key: "collect_from", label: "Collect from", type: "datetime", sort: true }, { key: "collect_to", label: "Collect until", type: "datetime", detail: true }, { key: "fee", label: "Transport fee", type: "money", detail: true }, { key: "fee_approved", label: "Fee approved", type: "bool", detail: true }, { key: "holder", label: "Goods are with", detail: true }, { key: "attempt", label: "Attempt", type: "number", detail: true }, { key: "farm_directions", label: "Directions", detail: true }, { key: "release_code", label: "Your release code", detail: true }, { key: "delivered_at", label: "Delivered", type: "datetime", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("PLANNED", "DISPATCHED", "DELIVERED", "FAILED", "RETURNED"), { name: "mode", label: "Transport", type: "select", options: opts("PICKUP", "FARMER", "CARRIER") }],
    create: { label: "Plan shipment", fields: [{ name: "order_id", label: "Order", type: "ref", ref: { ...ANY_ORDER, keep: (r) => ["CONFIRMED", "ALLOCATED"].includes(r.status) }, required: true }, { name: "mode", label: "Transport", type: "select", options: [{ value: "PICKUP", label: "The buyer collects" }, { value: "FARMER", label: "The farmer delivers" }, { value: "CARRIER", label: "A driver delivers" }], required: true, default: "CARRIER" }, ...ROUTE] },
    actions: [
      { key: "load", label: "Load a lot", path: "/cargo/scan", fixed: (r) => ({ shipment_id: r.id }), when: (r, c) => r.status === "PLANNED" && operator(r, c), fields: [{ name: "lot", label: "Lot code or label", required: true }, { name: "quantity", label: "Quantity (kg)", type: "number", hint: "Leave empty to load everything assigned to this order" }, { name: "package_count", label: "Packages", type: "number", default: "1" }, { name: "seal_ref", label: "Seal number" }], then: (_, r) => `/log/shipments?open=${r.id}` },
      { key: "fee", label: "Approve transport fee", path: "/shipments/{id}/plan", fixed: { approve_fee: true }, when: (r) => r.my_side === "BUYER" && r.status === "PLANNED" && !r.fee_approved },
      { key: "dispatch", label: "Start delivery", path: "/shipments/{id}/dispatch", when: (r, c) => ["PLANNED", "FAILED"].includes(r.status) && operator(r, c) && Number(r.quantity) > 0, fields: [{ name: "release_code", label: "Buyer's release code", hint: "Only when the buyer collects" }, NOTE] },
      { key: "proof", label: "Record arrival", path: "/proofs/record", fixed: (r) => ({ shipment_id: r.id }), when: (r, c) => ["DISPATCHED", "FAILED"].includes(r.status) && operator(r, c), fields: [{ name: "result", label: "Result", type: "select", options: [{ value: "DELIVERED", label: "Delivered" }, { value: "FAILED", label: "Could not deliver" }, { value: "RETURNED", label: "Brought back to the farm" }], required: true, default: "DELIVERED" }, { name: "recipient_ref", label: "Who received it, or who was absent", required: true }, { name: "proof_ref", label: "Photo or signed note", type: "evidence", required: true }, { name: "reason", label: "Reason", type: "textarea", hint: "Needed when it was not delivered" }], then: (res) => `/log/proofs?open=${res.id}` },
      { key: "edit", label: "Edit plan", perm: "update", path: "/shipments/{id}", edit: true, tone: "outline", when: (r) => r.status === "PLANNED", fields: ROUTE },
    ],
    links: [{ label: "Delivery note (PDF)", href: (r) => `/shipments/${r.id}/receipt`, download: "delivery.pdf" }, { label: "Cargo", href: (r) => `/log/cargo?shipment_id=${r.id}` }, { label: "Handoffs", href: (r) => `/log/handoffs?shipment_id=${r.id}` }, { label: "Delivery proofs", href: (r) => `/log/proofs?shipment_id=${r.id}` }],
  },
  "log/cargo": {
    title: "Cargo", purpose: "Lots loaded on a shipment, checked against the order.", api: "/cargo", module: "logistics", noHistory: true, name: (r) => `${r.shipment_label} · ${r.lot_label}`,
    cols: [{ key: "shipment_label", label: "Shipment" }, { key: "lot_label", label: "Lot" }, { key: "quantity", label: "Quantity", type: "kg" }, { key: "package_count", label: "Packages", type: "number" }, { key: "seal_ref", label: "Seal number" }, { key: "removed_at", label: "Removed", type: "datetime" }],
    actions: [{ key: "remove", label: "Unload", path: "/cargo/{id}/remove", tone: "danger", fields: [REASON], when: (r) => !r.removed_at, note: "Possible only before the delivery starts." }],
    links: [{ label: "Shipment", href: (r) => `/log/shipments?open=${r.shipment_id}` }],
  },
  "log/handoffs": {
    title: "Handoffs", purpose: "Who holds the goods, confirmed by the next holder.", api: "/handoffs", module: "logistics", noHistory: true, name: (r) => `${r.shipment_label} · ${r.next_holder}`,
    cols: [{ key: "at_time", label: "Time", type: "datetime", sort: true }, { key: "shipment_label", label: "Shipment" }, { key: "previous_holder", label: "From" }, { key: "next_holder", label: "To" }, { key: "kind", label: "Kind", type: "code" }, { key: "confirmed_at", label: "Confirmed", type: "datetime", detail: true }, { key: "confirmed_by_label", label: "Confirmed by", detail: true }, { key: "my_turn", label: "Your turn", type: "bool" }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Hand over goods", path: "/handoffs/record", perm: "manage", fields: [{ name: "shipment_id", label: "Shipment", type: "ref", ref: OPEN_SHIPMENTS("DISPATCHED", "FAILED"), required: true }, { name: "kind", label: "Kind", type: "select", options: [{ value: "ARRIVAL", label: "To the buyer" }, { value: "TRANSFER", label: "To another driver" }, { value: "RETURN", label: "Back to the farm" }], required: true, default: "ARRIVAL" }, { name: "next_driver_id", label: "Driver", type: "ref", ref: CARRIERS, show: (v) => v.kind === "TRANSFER" }] },
    actions: [{ key: "confirm", label: "I have the goods", path: "/handoffs/{id}/confirm", fields: [NOTE], when: (r) => r.my_turn, note: "This does not accept the quality." }],
    links: [{ label: "Shipment", href: (r) => `/log/shipments?open=${r.shipment_id}` }],
  },
  "log/proofs": {
    title: "Delivery proofs", purpose: "Arrival or a failed attempt, confirmed by the buyer.", api: "/proofs", module: "logistics", noHistory: true, name: (r) => `${r.shipment_label} / ${r.attempt}`,
    cols: [{ key: "captured_at", label: "Time", type: "datetime", sort: true }, { key: "shipment_label", label: "Shipment" }, { key: "result", label: "Result", type: "status" }, { key: "recipient_ref", label: "Received by" }, { key: "actor_label", label: "Recorded by", detail: true }, { key: "proof_ref", label: "Photo or signed note", type: "evidence", detail: true }, { key: "reason", label: "Reason", detail: true }, { key: "verified_at", label: "Confirmed", type: "datetime", detail: true }, { key: "verified_by_label", label: "Confirmed by", detail: true }, { key: "state", label: "Status", type: "status" }],
    actions: [
      { key: "verify", label: "Confirm arrival", path: "/proofs/{id}/verify", when: (r, c) => r.can_verify && trader(c), note: "You confirm the arrival, not the quality." },
      { key: "code", label: "Confirm with release code", path: "/proofs/{id}/verify", tone: "outline", when: (r, c) => r.result === "DELIVERED" && !r.verified_at && !trader(c), fields: [{ name: "release_code", label: "Buyer's release code", required: true }] },
    ],
    links: [{ label: "Shipment", href: (r) => `/log/shipments?open=${r.shipment_id}` }],
  },
  // ------------------------------------------------ M13 settlement
  "pay/intents": {
    title: "Payment requests", purpose: "The exact amount, receiver and reference for a deposit or a final balance.", api: "/intents", module: "settlement", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "order_label", label: "Order" }, { key: "purpose", label: "Purpose", type: "code" }, { key: "amount", label: "Amount", type: "money", sort: true }, { key: "provider", label: "Method" }, { key: "receiver_ref", label: "Receiver", detail: true }, { key: "external_ref", label: "Reference to write", detail: true }, { key: "expires_at", label: "Pay before", type: "datetime", sort: true }, { key: "invoice_label", label: "Invoice", detail: true }, { key: "overdue", label: "Time is over", type: "bool", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("PENDING", "VERIFIED", "APPLIED", "EXPIRED", "REVIEW", "FAILED"), { name: "purpose", label: "Purpose", type: "select", options: opts("DEPOSIT", "BALANCE") }],
    create: { label: "New payment request", path: "/intents/generate", perm: "manage", fields: [{ name: "order_id", label: "Order", type: "ref", ref: ANY_ORDER, required: true }, { name: "purpose", label: "Purpose", type: "select", options: opts("DEPOSIT", "BALANCE"), required: true }, { name: "provider", label: "Method", type: "select", options: [{ value: "KHQR", label: "KHQR" }, { value: "CASH", label: "Cash" }], required: true, default: "KHQR" }] },
    actions: [
      { key: "check", label: "Check expiry", path: "/intents/{id}/reconcile", fixed: { action: "CHECK" }, tone: "outline", when: (r) => r.status === "PENDING" && r.overdue },
      { key: "apply", label: "Apply late transfer", path: "/intents/{id}/reconcile", fixed: { action: "APPLY" }, fields: [REASON], when: (r, c) => finance(c) && r.status === "REVIEW" },
      { key: "refund", label: "Refund transfer", path: "/intents/{id}/reconcile", fixed: { action: "REFUND" }, tone: "danger", fields: [REASON], when: (r, c) => finance(c) && r.status === "REVIEW" },
    ],
    links: [{ label: "I have paid", href: (r) => `/pay/payments?create=1&intent_id=${r.id}&amount=${r.amount}`, when: (r) => r.status === "PENDING" && !r.overdue, perm: "manage" }, { label: "Payments", href: (r) => `/pay/payments?intent_id=${r.id}` }, { label: "Trade reconciliation", href: (r) => `/pay/workspace?order_id=${r.order_id}` }],
  },
  "pay/payments": {
    title: "Payments", purpose: "Transfers and cash. Money counts only after it is confirmed.", api: "/payments", module: "settlement", noHistory: true, search: true, name: (r) => r.transfer_ref,
    cols: [{ key: "transfer_ref", label: "Transfer reference" }, { key: "order_label", label: "Order" }, { key: "purpose", label: "Purpose", type: "code" }, { key: "method", label: "Method", type: "code" }, { key: "amount", label: "Amount", type: "money", sort: true }, { key: "received_at", label: "Recorded", type: "datetime" }, { key: "actor_label", label: "Recorded by", detail: true }, { key: "evidence_ref", label: "Receipt", type: "evidence", detail: true }, { key: "confirmed_at", label: "Confirmed", type: "datetime", sort: true, detail: true }, { key: "verified_by_label", label: "Confirmed by", detail: true }, { key: "statement_ref", label: "Statement line", detail: true }, { key: "refundable", label: "Can be refunded", type: "money", detail: true }, { key: "state", label: "Status", type: "status" }],
    filters: [{ name: "result", label: "Result", type: "select", options: opts("APPLIED", "REVIEW", "MISMATCH") }, { name: "method", label: "Method", type: "select", options: opts("TRANSFER", "CASH") }],
    create: { label: "Record payment", path: "/payments/record", perm: "manage", fields: [{ name: "intent_id", label: "Payment request", type: "ref", ref: INTENTS, required: true }, { name: "method", label: "Method", type: "select", options: opts("TRANSFER", "CASH"), required: true, default: "TRANSFER" }, { name: "amount", label: "Amount", type: "number", required: true }, { name: "transfer_ref", label: "Transfer or receipt number", required: true }, { name: "evidence_ref", label: "Receipt", type: "evidence" }] },
    actions: [{ key: "verify", label: "Confirm receipt", path: "/payments/{id}/verify", when: (r) => r.can_verify, note: "Compare amount, currency and reference with the bank statement or the counted cash.", fields: [{ name: "statement_ref", label: "Statement line or cash count", required: true }] }],
    links: [{ label: "Trade reconciliation", href: (r) => `/pay/workspace?order_id=${r.order_id}` }, { label: "Request refund", href: (r) => `/pay/refunds?create=1&payment_id=${r.id}`, when: (r) => Number(r.refundable) > 0, perm: "create" }],
  },
  "pay/invoices": {
    title: "Invoices", purpose: "Accepted weight at the agreed price, plus fees, less the deposit.", api: "/invoices", module: "settlement", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "order_label", label: "Order" }, { key: "buyer_label", label: "Buyer" }, { key: "seller_label", label: "Seller", detail: true }, { key: "accepted_qty", label: "Accepted", type: "kg" }, { key: "merchandise", label: "Produce value", type: "money" }, { key: "freight", label: "Freight", type: "money", detail: true }, { key: "tax", label: "Tax", type: "money", detail: true }, { key: "deposit", label: "Less deposit", type: "money", detail: true }, { key: "due", label: "To pay", type: "money", sort: true }, { key: "paid", label: "Paid", type: "money", detail: true }, { key: "outstanding", label: "Outstanding", type: "money" }, { key: "issued_at", label: "Issued", type: "datetime", detail: true }, { key: "settled_at", label: "Settled", type: "datetime", detail: true }, { key: "adjusts_label", label: "Replaces", detail: true }, { key: "adjusted_by_label", label: "Replaced by", detail: true }, { key: "reason", label: "Reason", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("DRAFT", "ISSUED", "SETTLED", "ADJUSTED")],
    create: { label: "New invoice", when: finance, fields: [{ name: "order_id", label: "Order", type: "ref", ref: { ...ANY_ORDER, keep: (r) => ["DELIVERED", "DISPUTED", "ALLOCATED"].includes(r.status) }, required: true }, ...CHARGES] },
    actions: [
      { key: "issue", label: "Issue invoice", path: "/invoices/{id}/issue", when: (r, c) => r.status === "DRAFT" && finance(c), note: "An issued invoice can only be replaced by an adjustment." },
      { key: "edit", label: "Edit", perm: "update", path: "/invoices/{id}", edit: true, tone: "outline", when: (r, c) => r.status === "DRAFT" && finance(c), fields: CHARGES },
      { key: "adjust", label: "Adjust invoice", path: "/invoices/{id}/adjust", tone: "outline", when: (r, c) => r.status === "ISSUED" && finance(c), fields: [...CHARGES, REASON], then: (res) => `/pay/invoices?open=${res.id}` },
    ],
    links: [{ label: "Settlement statement (PDF)", href: (r) => `/invoices/${r.id}/statement`, download: "statement.pdf" }, { label: "Pay the balance", href: (r) => `/pay/intents?create=1&order_id=${r.order_id}&purpose=BALANCE`, when: (r) => r.my_side === "BUYER" && r.status === "ISSUED" && Number(r.outstanding) > 0, perm: "manage" }, { label: "Trade reconciliation", href: (r) => `/pay/workspace?order_id=${r.order_id}` }],
  },
  "pay/refunds": {
    title: "Refunds", purpose: "Money returned to the buyer, approved by a second finance officer.", api: "/refunds", module: "settlement", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "order_label", label: "Order" }, { key: "payment_label", label: "Payment", detail: true }, { key: "amount", label: "Amount", type: "money", sort: true }, { key: "reason", label: "Reason" }, { key: "requested_by_label", label: "Requested by", detail: true }, { key: "approved_by_label", label: "Approved by", detail: true }, { key: "payout_ref", label: "Payout reference", detail: true }, { key: "paid_at", label: "Paid", type: "datetime", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("REQUESTED", "APPROVED", "SUBMITTED", "PAID", "UNCERTAIN", "FAILED")],
    create: { label: "Request refund", when: finance, fields: [{ name: "payment_id", label: "Payment", type: "ref", ref: { path: "/payments", label: (r) => `${r.transfer_ref}, ${r.refundable} ${r.currency}`, keep: (r) => Number(r.refundable) > 0 }, required: true }, { name: "amount", label: "Amount", type: "number", required: true }, REASON] },
    actions: [
      { key: "approve", label: "Approve refund", path: "/refunds/{id}/approve", when: (r, c) => r.status === "REQUESTED" && finance(c) && !r.requested_by_me },
      { key: "edit", label: "Edit", perm: "update", path: "/refunds/{id}", edit: true, tone: "outline", when: (r, c) => r.status === "REQUESTED" && finance(c), fields: [{ name: "amount", label: "Amount", type: "number", required: true }, REASON] },
      { key: "sent", label: "Payout sent", path: "/refunds/{id}/reconcile", fixed: { result: "SUBMITTED" }, when: (r, c) => r.status === "APPROVED" && finance(c), fields: [{ name: "payout_ref", label: "Payout reference", required: true }], note: "Make the payout in your bank first. This only records it." },
      { key: "result", label: "Record bank result", path: "/refunds/{id}/reconcile", when: (r, c) => ["SUBMITTED", "UNCERTAIN"].includes(r.status) && finance(c), fields: [{ name: "result", label: "Result", type: "select", options: [{ value: "PAID", label: "Paid" }, { value: "UNCERTAIN", label: "Not clear yet" }, { value: "FAILED", label: "Failed" }], required: true }, NOTE] },
    ],
    links: [{ label: "Payment", href: (r) => `/pay/payments?open=${r.payment_id}` }],
  },
  // ------------------------------------------------ M14 reputation
  "rat/reviews": {
    title: "Reviews", purpose: "Both sides may review each other once, after a completed trade.", api: "/reviews", module: "reputation", search: true, noHistory: true, name: (r) => `${r.target_label} · ${r.stars}`,
    cols: [{ key: "target_label", label: "About" }, { key: "author_org_label", label: "By" }, { key: "stars", label: "Stars", type: "number", sort: true }, { key: "text", label: "Review" }, { key: "submitted_at", label: "Sent", type: "datetime", sort: true }, { key: "moderation_reason", label: "Moderation reason", detail: true }, { key: "moderation_state", label: "Status", type: "status" }],
    filters: [{ name: "stars", label: "Stars", type: "select", options: STARS.options }],
    create: { label: "Write a review", when: trader, fields: [{ name: "order_id", label: "Order", type: "ref", ref: { ...MY_ORDERS, keep: (r) => !!r.my_side && r.status === "COMPLETED" }, required: true }, STARS, { name: "text", label: "Review", type: "textarea" }] },
    actions: [
      { key: "submit", label: "Publish review", path: "/reviews/{id}/submit", when: (r) => r.is_mine && r.moderation_state === "DRAFT" },
      { key: "edit", label: "Edit", perm: "create", path: "/reviews/{id}", edit: true, tone: "outline", when: (r) => r.is_mine && r.moderation_state === "DRAFT", fields: [STARS, { name: "text", label: "Review", type: "textarea" }] },
      { key: "hide", label: "Hide", path: "/reviews/{id}/moderate", fixed: { action: "HIDE" }, tone: "danger", fields: [REASON], when: (r, c) => c.reviewer && r.moderation_state === "VISIBLE" },
      { key: "restore", label: "Show again", path: "/reviews/{id}/moderate", fixed: { action: "RESTORE" }, fields: [REASON], when: (r, c) => c.reviewer && r.moderation_state === "HIDDEN" },
    ],
  },
  "rat/scores": {
    title: "Ratings", purpose: "The average of visible reviews. No reviews means no rating, not zero.", api: "/scores", module: "reputation", name: (r) => r.organization_label,
    cols: [{ key: "organization_label", label: "Organization" }, { key: "stars", label: "Average", type: "number" }, { key: "eligible_count", label: "Reviews", type: "number", sort: true }, { key: "cutoff", label: "Calculated", type: "datetime" }],
    create: { label: "Show a rating", fields: [{ name: "organization_id", label: "Organization", type: "ref", ref: ORGS, required: true }] },
    actions: [{ key: "calculate", label: "Calculate again", path: "/scores/{id}/calculate", tone: "outline" }],
    links: [{ label: "Reviews", href: (r) => `/rat/reviews?target_id=${r.organization_id}` }],
  },
  "rat/complaints": {
    title: "Complaints", purpose: "Reports of false availability, identity abuse or misleading prices. Private to you and the reviewer.", api: "/complaints", module: "reputation", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "target_org_label", label: "About" }, { key: "target_ref", label: "Record" }, { key: "category", label: "Category", type: "code" }, { key: "description", label: "What happened", detail: true }, { key: "evidence_ref", label: "Evidence", type: "evidence", detail: true }, { key: "reporter_label", label: "Reported by", detail: true }, { key: "owner_label", label: "Reviewer" }, { key: "action", label: "Action taken", type: "code", detail: true }, { key: "outcome", label: "Outcome", detail: true }, { key: "closed_at", label: "Closed", type: "datetime", sort: true, detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("OPEN", "REVIEWING", "CLOSED"), { name: "category", label: "Category", type: "select", options: opts("FALSE_AVAILABILITY", "IDENTITY_ABUSE", "MISLEADING_PRICE") }],
    create: { label: "Report a problem", path: "/complaints/open", perm: "manage", when: (c) => !c.staff || c.roleCode === "SUPER_ADMIN", fields: [{ name: "category", label: "Category", type: "select", options: opts("FALSE_AVAILABILITY", "IDENTITY_ABUSE", "MISLEADING_PRICE"), required: true }, { name: "listing_id", label: "Listing", type: "ref", ref: { ...MY_LISTINGS, keep: (r) => !r.is_mine }, hint: "Choose the listing or the order" }, { name: "order_id", label: "Order", type: "ref", ref: MY_ORDERS }, { name: "description", label: "What happened", type: "textarea", required: true }, { name: "evidence_ref", label: "Evidence", type: "evidence" }] },
    actions: [
      { key: "review", label: "Start review", path: "/complaints/{id}/close", fixed: { step: "REVIEW" }, when: (r) => r.is_owner && r.status === "OPEN" },
      { key: "close", label: "Close case", path: "/complaints/{id}/close", fixed: { step: "CLOSE" }, when: (r) => r.is_owner && r.status !== "CLOSED", fields: [{ name: "action", label: "Action taken", type: "select", options: [{ value: "NONE", label: "No action" }, { value: "WARNING", label: "Warning" }, { value: "SUSPEND", label: "Suspend from new trades" }], required: true }, { name: "outcome", label: "Outcome", type: "textarea", required: true }] },
    ],
    links: [{ label: "Appeal this decision", href: (r) => `/rat/appeals?create=1&complaint_id=${r.id}`, when: (r) => r.can_appeal, perm: "create" }],
  },
  "rat/appeals": {
    title: "Appeals", purpose: "A second, independent review of a decision against your organization.", api: "/appeals", module: "reputation", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "complaint_label", label: "Case" }, { key: "requester_org_label", label: "Organization" }, { key: "reason", label: "Reason" }, { key: "reviewer_label", label: "Reviewer" }, { key: "outcome", label: "Outcome", detail: true }, { key: "decided_at", label: "Decided", type: "datetime", sort: true, detail: true }, { key: "status", label: "Status", type: "status" }],
    create: { label: "New appeal", when: trader, fields: [{ name: "complaint_id", label: "Case", type: "ref", ref: { path: "/complaints", label: (r) => `${r.doc_no}: ${r.outcome}`, keep: (r) => r.can_appeal }, required: true }, { name: "reason", label: "Why the decision is wrong", type: "textarea", required: true }] },
    actions: [
      { key: "submit", label: "Send appeal", path: "/appeals/{id}/submit", when: (r) => r.is_mine && r.status === "DRAFT" },
      { key: "edit", label: "Edit", perm: "create", path: "/appeals/{id}", edit: true, tone: "outline", when: (r) => r.is_mine && r.status === "DRAFT", fields: [{ name: "reason", label: "Why the decision is wrong", type: "textarea", required: true }] },
      { key: "decide", label: "Decide appeal", path: "/appeals/{id}/decide", when: (r) => r.is_reviewer && r.status === "SUBMITTED", fields: [{ name: "decision", label: "Decision", type: "select", options: [{ value: "UPHELD", label: "The decision stays" }, { value: "OVERTURNED", label: "The decision is lifted" }], required: true }, { name: "outcome", label: "Outcome", type: "textarea", required: true }] },
    ],
    links: [{ label: "Case", href: (r) => `/rat/complaints?open=${r.complaint_id}` }],
  },
  // ------------------------------------------------ M15 alerts
  "alt/subscriptions": {
    title: "Alert channels", purpose: "Where alerts reach you. Nothing is sent without your consent.", api: "/subscriptions", module: "alerts", name: (r) => (r.channel === "TELEGRAM" ? "Telegram" : "Inbox"),
    cols: [{ key: "channel", label: "Channel", type: "code" }, { key: "destination_ref", label: "Sent to" }, { key: "locale", label: "Language" }, { key: "consent_at", label: "Agreed at", type: "datetime", sort: true }, { key: "disabled_at", label: "Stopped at", type: "datetime", detail: true }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Add channel", fields: [{ name: "channel", label: "Channel", type: "select", options: [{ value: "TELEGRAM", label: "Telegram" }, { value: "IN_APP", label: "Inbox" }], required: true, default: "TELEGRAM" }, LOCALE] },
    actions: [
      { key: "subscribe", label: "Agree and start", path: "/subscriptions/{id}/subscribe", fixed: (r) => ({ consent: true, ...(r.channel === "TELEGRAM" ? { init_data: telegramData() } : {}) }), when: (r) => r.is_mine && r.state === "DRAFT", note: "You agree to receive harvest and trade alerts here. For Telegram, open this page from the bot's menu button. You can stop at any time." },
      { key: "revoke", label: "Stop alerts", path: "/subscriptions/{id}/revoke", tone: "danger", fields: [REASON], when: (r) => r.is_mine && r.state !== "REVOKED", note: "Notices that your trades need stay in the inbox." },
    ],
  },
  "alt/notifications": {
    title: "Harvest alerts", purpose: "Alerts with their source and revision. Reading one is not an order or a signature.", api: "/notifications", module: "alerts", search: true, name: (r) => r.title,
    cols: [{ key: "created_at", label: "Time", type: "datetime" }, { key: "title", label: "Title" }, { key: "message", label: "Message", detail: true }, { key: "event_type", label: "Event", type: "code" }, { key: "revision", label: "Revision", type: "number", detail: true }, { key: "source_ref", label: "Source", detail: true }, { key: "ack_at", label: "Confirmed as read", type: "datetime" }, { key: "state", label: "Status", type: "status" }],
    filters: [{ name: "state", label: "Status", type: "select", options: opts("DELIVERED", "ACKNOWLEDGED", "SUPERSEDED") }],
    create: { label: "Tell my buyers", path: "/notifications/generate", perm: "manage", when: (c) => c.canSell, fields: [{ name: "forecast_id", label: "Forecast", type: "ref", ref: { path: "/forecasts", params: { status: "PUBLISHED" }, label: (r) => `${r.doc_no}, ${r.crop_label ?? ""}`, keep: (r) => "reserve_rate" in r }, required: true }, { name: "event", label: "Event", type: "select", options: [{ value: "HARVEST_WINDOW", label: "Expected harvest dates" }, { value: "HARVEST_READY", label: "The harvest is ready" }], required: true }] },
    actions: [{ key: "ack", label: "I have read this", path: "/notifications/{id}/acknowledge", fixed: (r) => ({ revision: r.revision }), when: (r) => r.state === "DELIVERED" }],
    links: [{ label: "Open record", href: (r) => r.href, when: (r) => !!r.href }, { label: "Chat copies", href: (r) => `/alt/deliveries?notification_id=${r.id}` }],
  },
  "alt/deliveries": {
    title: "Chat deliveries", purpose: "Telegram copies of your alerts, with every retry.", api: "/deliveries", module: "alerts", search: true, name: (r) => r.notification_label,
    cols: [{ key: "notification_label", label: "Alert" }, { key: "channel", label: "Channel", type: "code" }, { key: "attempts", label: "Attempts", type: "number", sort: true }, { key: "next_at", label: "Next attempt", type: "datetime", sort: true }, { key: "provider_ref", label: "Telegram message", detail: true }, { key: "error", label: "Problem", detail: true }, { key: "outcome", label: "Status", type: "status" }],
    filters: [{ name: "outcome", label: "Status", type: "select", options: opts("PENDING", "RETRY", "SENT", "FAILED", "SUPPRESSED") }],
    actions: [{ key: "retry", label: "Try again now", path: (r) => `/deliveries/${r.id}/${r.outcome === "PENDING" ? "dispatch" : "retry"}`, when: (r) => r.can_retry }],
  },
  "alt/chat-links": {
    title: "Chat links", purpose: "A short link to one trade, for your own use in Telegram. It ends after 15 minutes.", api: "/chat-links", module: "alerts", name: (r) => r.order_label,
    cols: [{ key: "order_label", label: "Order" }, { key: "purpose", label: "What the link allows", type: "code" }, { key: "issued_at", label: "Issued", type: "datetime" }, { key: "expires_at", label: "Ends", type: "datetime", sort: true }, { key: "used_at", label: "Used", type: "datetime", detail: true }, { key: "state", label: "Status", type: "status" }],
    create: { label: "New chat link", when: trader, fields: [{ name: "order_id", label: "Order", type: "ref", ref: MY_ORDERS, required: true }, LINK_PURPOSE] },
    actions: [
      { key: "issue", label: "Issue link", path: "/chat-links/{id}/issue", when: (r) => r.is_mine && ["DRAFT", "ACTIVE", "EXPIRED"].includes(r.state), note: "The link is shown once and works only for your account.", reveal: (res) => `${window.location.origin}${res.path}` },
      { key: "revoke", label: "Revoke link", path: "/chat-links/{id}/revoke", tone: "danger", fields: [REASON], when: (r) => r.is_mine && ["ACTIVE", "DRAFT"].includes(r.state) },
    ],
    links: [{ label: "Order", href: (r) => `/res/orders?open=${r.order_id}`, module: "orders" }],
  },
  // ------------------------------------------------ M16 governance
  "gov/reports": {
    title: "Reports", purpose: "Saved figures with their cutoff time. Later changes do not touch them.", api: "/reports", module: "governance", search: true, name: (r) => r.title,
    cols: [{ key: "title", label: "Report", type: "label" }, { key: "report_code", label: "Code", sort: true }, { key: "cutoff", label: "Data until", type: "datetime", sort: true }, { key: "row_count", label: "Rows", type: "number" }, { key: "owner_label", label: "Run by" }, { key: "organization_label", label: "Organization", detail: true }, { key: "filters", label: "Filters", type: "json", detail: true }, { key: "rows", label: "Figures", type: "report", detail: true }],
    create: { label: "Run report", path: "/reports/run", perm: "manage", fields: [{ name: "report_code", label: "Report", type: "ref", ref: { path: "/workspace/report-catalogue", label: (r) => `${r.code}, ${r.title}` }, required: true }, { name: "start", label: "From", type: "date" }, { name: "end", label: "Until", type: "date", hint: "Leave empty for now" }, { name: "organization_id", label: "Organization", type: "ref", ref: ORGS, hint: "Its members may then read this report" }] },
    actions: [{ key: "export", label: "Export", path: "/reports/{id}/export", fields: [FORMAT], then: (res) => `/gov/exports?open=${res.id}` }],
    links: [{ label: "Exports", href: (r) => `/gov/exports?report_id=${r.id}` }],
  },
  "gov/audits": {
    title: "Audit trail", purpose: "Who did what, when and why. Entries cannot be changed or deleted.", api: "/audits", module: "governance", search: true, noHistory: true, name: (r) => r.object_ref,
    cols: [{ key: "at_time", label: "Time", type: "datetime" }, { key: "actor_label", label: "Person" }, { key: "role_code", label: "Role", type: "code" }, { key: "action", label: "Action", type: "code" }, { key: "entity_type", label: "Record", type: "label" }, { key: "object_ref", label: "Record reference", detail: true }, { key: "outcome", label: "Result", type: "status" }, { key: "reason", label: "Reason", detail: true }, { key: "correlation_ref", label: "Operation", detail: true }, { key: "old_values", label: "Before", type: "json", detail: true }, { key: "new_values", label: "After", type: "json", detail: true }],
    create: { label: "Record a justification", path: "/audits/record", perm: "manage", when: (c) => ["SUPER_ADMIN", "MARKETPLACE_AUDITOR"].includes(c.roleCode), fields: [{ name: "action", label: "Kind", type: "select", options: opts("OVERRIDE", "RESTRICTED_APPROVAL", "EXCEPTION", "REVIEW_NOTE"), required: true }, { name: "object_ref", label: "Record reference", required: true, hint: "Type and id, for example Order:5f0c…" }, { name: "previous_ref", label: "Earlier record" }, REASON] },
    actions: [{ key: "export", label: "Export this record's trail", path: "/audits/{id}/export", fields: [FORMAT], tone: "outline", then: (res) => `/gov/exports?open=${res.id}` }],
    links: [{ label: "All entries of this record", href: (r) => `/gov/audits?entity_id=${String(r.object_ref).split(":")[1] ?? ""}`, when: (r) => String(r.object_ref).includes(":") }],
  },
  "gov/reconciliations": {
    title: "Nightly differences", purpose: "Stock and money are compared every night. Each difference stays here until someone explains it.", api: "/reconciliations", module: "governance", search: true, noHistory: true, name: (r) => `${humanize(r.kind)} · ${r.source_no}`,
    cols: [{ key: "found_at", label: "Found", type: "datetime", sort: true }, { key: "kind", label: "Check", type: "code" }, { key: "source_no", label: "Record" }, { key: "expected", label: "Expected", type: "number" }, { key: "actual", label: "Recorded", type: "number" }, { key: "difference", label: "Difference", type: "number" }, { key: "unit", label: "Unit" }, { key: "detail", label: "Explanation", detail: true }, { key: "source_id", label: "Record reference", detail: true }, { key: "resolved_at", label: "Closed on", type: "datetime", detail: true }, { key: "resolved_by_label", label: "Closed by", detail: true }, { key: "resolution", label: "Result of the review", detail: true }, { key: "state", label: "Status", type: "status" }],
    filters: [{ name: "kind", label: "Check", type: "select", options: opts("POOL", "LOT", "LOT_PLACE", "ADVANCE", "BALANCE", "REFUND") }],
    actions: [{ key: "resolve", label: "Close difference", path: "/reconciliations/{id}/resolve", perm: "view", when: (r, c) => r.state === "OPEN" && ["SUPER_ADMIN", "PLATFORM_ADMINISTRATOR", "FINANCE_OFFICER"].includes(c.roleCode), fields: [{ name: "resolution", label: "Result of the review", type: "textarea", required: true }], note: "This records your review. Stock and money are corrected with their own actions." }],
  },
  "gov/events": {
    title: "Partner events", purpose: "Signed payment messages. Each one is checked and counted once.", api: "/events", module: "governance", search: true, noHistory: true, name: (r) => r.event_ref,
    cols: [{ key: "received_at", label: "Received", type: "datetime", sort: true }, { key: "source", label: "Partner" }, { key: "event_ref", label: "Event number" }, { key: "transaction_ref", label: "Transfer reference" }, { key: "payload", label: "Content", type: "json", detail: true }, { key: "digest", label: "Document digest", detail: true }, { key: "replayed_at", label: "Tried again", type: "datetime", detail: true }, { key: "replay_result", label: "Result of the retry", type: "status", detail: true }, { key: "result", label: "Result", type: "status" }],
    filters: [{ name: "result", label: "Result", type: "select", options: opts("APPLIED", "REVIEW", "MISMATCH", "UNMATCHED", "DUPLICATE", "CONFLICT", "UNVERIFIED") }],
    actions: [{ key: "replay", label: "Try again", path: "/events/{id}/replay", fields: [NOTE], when: (r) => !["UNVERIFIED", "CONFLICT"].includes(r.result), note: "Money that was already counted is never counted again." }],
  },
  "gov/exports": {
    title: "Exports", purpose: "Private files made from saved reports. Each file ends after 10 minutes.", api: "/exports", module: "governance", search: true, name: (r) => `${r.report_label ?? ""} · ${r.format}`,
    cols: [{ key: "report_label", label: "Report", type: "label" }, { key: "format", label: "Format" }, { key: "requested_by_label", label: "Requested by" }, { key: "created_at", label: "Made at", type: "datetime" }, { key: "expires_at", label: "Ends", type: "datetime", sort: true }, { key: "checksum", label: "Checksum", detail: true }, { key: "revoke_reason", label: "Reason", detail: true }, { key: "state", label: "Status", type: "status" }],
    create: { label: "New export", path: "/exports/generate", perm: "manage", fields: [{ name: "report_id", label: "Report", type: "ref", ref: REPORTS, required: true }, FORMAT] },
    actions: [{ key: "revoke", label: "Revoke file", path: "/exports/{id}/revoke", tone: "danger", fields: [REASON], when: (r) => r.state === "READY" && r.is_mine }],
    links: [{ label: "Download file", href: (r) => `/exports/${r.id}/download`, download: "export", when: (r) => r.state === "READY" }, { label: "Report", href: (r) => `/gov/reports?open=${r.report_id}` }],
  },
};
