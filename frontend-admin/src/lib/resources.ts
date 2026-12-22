// One entry per SRS resource screen. components/resource-page.tsx renders them all.
// `when` only hides buttons that cannot work; the server checks every rule again.
import { humanize, localDay } from "@/lib/format";
import {
  opts, AS_ENTERED, CURRENCY, UNIT, NOTE, REASON, status, PROVINCES, province, CROPS, ORGS, USERS, MY_FARMS, MY_SEASONS, MY_FORECASTS, MY_POOLS, OPEN_LISTINGS, MY_LISTINGS, MY_REQUESTS, MY_ORDERS, own,
  type Field, type Resource, type Row,
} from "@/lib/resource-kit";
import { TRADE } from "@/lib/resources-trade";

export type * from "@/lib/resource-kit";
export { PROVINCES } from "@/lib/resource-kit";

const FORECAST_FIELDS: Field[] = [
  { name: "start_on", label: "Harvest from", type: "date", required: true },
  { name: "end_on", label: "Harvest to", type: "date", required: true },
  UNIT,
  { name: "estimate", label: "Expected quantity", type: "number", required: true },
  { name: "reserve_rate", label: "Safety reserve (0 to 1)", type: "number", default: "0.1", hint: "0.1 keeps 10% of the estimate unsold" },
  { name: "method_notes", label: "How this was estimated", type: "textarea" },
];
const STAGE_FIELDS: Field[] = [
  { name: "stage", label: "Growth stage", type: "select", options: opts("PLANTED", "VEGETATIVE", "FLOWERING", "FRUITING", "MATURING", "HARVESTING"), required: true },
  { name: "observed_on", label: "Observed on", type: "date", required: true, default: () => localDay() },
];
const COUNTER_FIELDS: Field[] = [
  UNIT,
  { name: "quantity", label: "Quantity", type: "number", required: true },
  { name: "price", label: "Price per unit", type: "number", required: true },
  { name: "due_on", label: "Delivery date", type: "date", required: true },
  { name: "expires_at", label: "Answer by", type: "datetime", required: true },
];
const MEMBER_ROLES = opts("FARMER", "BUYER", "COOPERATIVE_AGENT", "QUALITY_INSPECTOR", "DISPATCHER", "FINANCE_OFFICER", "DELIVERY_DRIVER");
const ORG_KINDS = opts("HOUSEHOLD_FARMER", "COOPERATIVE", "INDIVIDUAL", "BUSINESS_BUYER");
const MILESTONES = opts("FORECAST_REVIEW", "PICKING_READINESS", "FIELD_TASK");
const FULFILMENT = opts("PICKUP", "DELIVERY");
const LISTING_FIELDS: Field[] = [
  { name: "headline", label: "Headline", required: true },
  { name: "mode", label: "Sale type", type: "select", options: [{ value: "FORWARD", label: "Forward sale (before harvest)" }, { value: "READY", label: "Ready stock" }], default: "FORWARD", required: true },
  { name: "grade", label: "Grade", required: true, default: "A" },
  UNIT,
  { name: "rate", label: "Price per unit", type: "number", required: true },
  CURRENCY,
  { name: "minimum", label: "Minimum order", type: "number", required: true, default: "500" },
  { name: "step", label: "Order step", type: "number", required: true, default: "50" },
  { name: "expires_at", label: "Listing ends", type: "datetime", required: true },
  { name: "fulfillment", to: "terms.fulfillment", label: "Collection or delivery", type: "refs", options: FULFILMENT, default: ["PICKUP"], required: true },
  { name: "notes", to: "terms.notes", label: "Terms and notes", type: "textarea" },
];
const REQUEST_FIELDS: Field[] = [
  { name: "grade", label: "Grade", required: true, default: "A" },
  UNIT,
  { name: "quantity", label: "Quantity", type: "number", required: true },
  { name: "required_on", label: "Needed on", type: "date", required: true },
  { name: "location", label: "Delivery place", required: true },
  { name: "budget", label: "Highest price per unit", type: "number" },
  CURRENCY,
];
const SAMPLE_FIELDS: Field[] = [
  province("area", "Province"),
  { name: "market", label: "Market", required: true },
  { name: "grade", label: "Grade", required: true, default: "A" },
  { name: "unit", label: "Unit", required: true, default: "kg", hint: "kg, tonne, or a local unit such as crate" },
  CURRENCY,
  { name: "amount", label: "Price per unit", type: "number", required: true },
  { name: "observed_on", label: "Observed on", type: "date", required: true, default: () => localDay() },
  { name: "source", label: "Source", required: true },
];

// ---------------------------------------------------------------- screens
export const RESOURCES: Record<string, Resource> = {
  // ------------------------------------------------ M01 marketplace access
  "iam/users": {
    title: "Marketplace users", purpose: "Verify a phone or linked Telegram identity before permitting trade.", api: "/users", module: "users", name: (r) => r.full_name_en,
    cols: [
      { key: "full_name_en", label: "Name" }, { key: "full_name_km", label: "Khmer name", detail: true }, { key: "phone", label: "Phone" }, { key: "role_code", label: "Role", type: "code" },
      { key: "verified", label: "Verified", type: "bool" }, { key: "is_active", label: "Active", type: "bool" }, { key: "preferred_lang", label: "Language", detail: true },
      { key: "telegram_ref", label: "Telegram", detail: true }, { key: "last_login_at", label: "Last sign-in", type: "datetime" },
    ],
    create: {
      label: "Register user", path: "/users/register", perm: "manage",
      fields: [
        { name: "full_name_en", label: "Full Name (EN)", required: true }, { name: "full_name_km", label: "Full Name (KM)" },
        { name: "phone", label: "Phone", hint: "A phone number or a Telegram name is required" }, { name: "telegram_ref", label: "Telegram" },
        { name: "role_code", label: "Role", type: "select", options: MEMBER_ROLES, default: "BUYER", required: true },
        { name: "locale", label: "Language", type: "select", options: [{ value: "km", label: "Khmer" }, { value: "en", label: "English" }], default: "km", required: true },
        province("region", "Province"),
      ],
    },
    actions: [{ key: "disable", label: "Disable account", path: "/users/{id}/disable", fields: [REASON], tone: "danger", when: (r, c) => r.is_active && r.id !== c.userId, note: "The user is signed out at once." }],
    links: [{ label: "Memberships", href: (r) => `/iam/memberships?user_id=${r.id}` }],
  },
  "iam/organizations": {
    title: "Organizations", purpose: "Household farmers, cooperatives, individuals and business buyers.", api: "/organizations", module: "users", search: true, name: (r) => r.name_en,
    cols: [
      { key: "name_en", label: "Name", sort: true }, { key: "name_km", label: "Khmer name" }, { key: "kind", label: "Kind", type: "code" }, { key: "region", label: "Province" },
      { key: "base_currency", label: "Currency", detail: true }, { key: "verified", label: "Verified", type: "bool" }, { key: "active", label: "Active", type: "bool" },
    ],
    filters: [{ name: "kind", label: "Kind", type: "select", options: ORG_KINDS }],
    create: {
      label: "New organization",
      fields: [
        { name: "kind", label: "Kind", type: "select", options: ORG_KINDS, required: true, default: "HOUSEHOLD_FARMER" }, { name: "name_en", label: "Name (EN)", required: true },
        { name: "name_km", label: "Name (KM)", required: true }, province("region", "Province"), { ...CURRENCY, name: "base_currency", label: "Base currency" },
      ],
    },
    actions: [
      { key: "activate", label: "Activate", path: "/organizations/{id}/activate", when: (r, c) => !r.active && "row_version" in r && c.roleCode !== "FARMER", note: "Sellers need an approved verification first." },
      { key: "edit", label: "Edit", perm: "update", path: "/organizations/{id}", edit: true, tone: "outline", when: (r) => "row_version" in r, fields: [{ name: "name_en", label: "Name (EN)", required: true }, { name: "name_km", label: "Name (KM)", required: true }, province("region", "Province")] },
      { key: "suspend", label: "Suspend", path: "/organizations/{id}/suspend", fields: [REASON], tone: "danger", when: (r) => r.active && "row_version" in r, note: "New trades stop. Existing records stay readable." },
    ],
    links: [{ label: "Memberships", href: (r) => `/iam/memberships?organization_id=${r.id}` }, { label: "Verifications", href: (r) => `/iam/verifications?organization_id=${r.id}` }],
  },
  "iam/memberships": {
    title: "Memberships", purpose: "Who may act for which organization, in which role and until when.", api: "/memberships", module: "users", search: true, name: (r) => `${r.user_label} · ${r.organization_label}`,
    cols: [
      { key: "user_label", label: "User" }, { key: "organization_label", label: "Organization" }, { key: "role_code", label: "Role", type: "code" },
      { key: "starts_at", label: "Starts", type: "datetime", sort: true }, { key: "ends_at", label: "Ends", type: "datetime", sort: true }, { key: "state", label: "Status", type: "status" },
    ],
    filters: [{ name: "role_code", label: "Role", type: "select", options: MEMBER_ROLES }],
    create: {
      label: "Add member",
      fields: [
        { name: "user_id", label: "User", type: "ref", ref: USERS, required: true }, { name: "organization_id", label: "Organization", type: "ref", ref: ORGS, required: true },
        { name: "role_code", label: "Role", type: "select", options: MEMBER_ROLES, required: true, default: "BUYER" }, { name: "starts_at", label: "Starts", type: "datetime" },
        { name: "ends_at", label: "Ends", type: "datetime", hint: "Leave empty for open-ended access" },
      ],
    },
    actions: [
      { key: "assign", label: "Change role", path: "/memberships/{id}/assign", tone: "outline", when: (r) => r.state !== "ENDED", fields: [{ name: "role_code", label: "Role", type: "select", options: MEMBER_ROLES, required: true, default: "BUYER" }, { name: "ends_at", label: "Ends", type: "datetime" }] },
      { key: "revoke", label: "Revoke", path: "/memberships/{id}/revoke", fields: [REASON], tone: "danger", when: (r) => r.state !== "ENDED" },
    ],
  },
  "iam/verifications": {
    title: "Verifications", purpose: "Private identity evidence, reviewed by somebody other than the submitter.", api: "/verifications", module: "users", search: true, name: (r) => r.doc_no,
    cols: [
      { key: "doc_no", label: "Number", sort: true }, { key: "organization_label", label: "Organization" }, { key: "status", label: "Status", type: "status" },
      { key: "submitted_by_label", label: "Submitted by", detail: true }, { key: "review_by_label", label: "Reviewed by" }, { key: "expires_on", label: "Expires", type: "date", sort: true },
      { key: "reason", label: "Reason", detail: true }, { key: "evidence_ref", label: "Evidence", type: "evidence", detail: true },
    ],
    filters: [status("DRAFT", "SUBMITTED", "APPROVED", "REJECTED", "EXPIRED")],
    create: { label: "New verification", fields: [{ name: "organization_id", label: "Organization", type: "ref", ref: ORGS, required: true }, { name: "evidence_ref", label: "Evidence", type: "evidence", required: true }, { name: "expires_on", label: "Expires", type: "date" }] },
    actions: [
      { key: "submit", label: "Submit for review", path: "/verifications/{id}/submit", when: (r) => r.status === "DRAFT" },
      { key: "approve", label: "Approve", path: "/verifications/{id}/decide", fixed: { decision: "APPROVE" }, fields: [{ name: "expires_on", label: "Valid until", type: "date" }], when: (r, c) => r.status === "SUBMITTED" && c.reviewer && r.submitted_by !== c.userId },
      { key: "reject", label: "Reject", path: "/verifications/{id}/decide", fixed: { decision: "REJECT" }, fields: [REASON], tone: "danger", when: (r, c) => r.status === "SUBMITTED" && c.reviewer && r.submitted_by !== c.userId },
    ],
  },
  // ------------------------------------------------ M02 farms
  "far/farms": {
    title: "Farms", purpose: "Each producing farm under a verified seller.", api: "/farms", module: "farms", search: true, name: (r) => r.display_name,
    cols: [
      { key: "display_name", label: "Farm", sort: true }, { key: "province", label: "Province", sort: true }, { key: "district", label: "District", detail: true }, { key: "commune", label: "Commune" },
      { key: "public_area", label: "Area shown to buyers" }, { key: "verified", label: "Verified", type: "bool" }, { key: "published_at", label: "Published", type: "datetime" }, { key: "organization_label", label: "Organization", detail: true },
    ],
    filters: [province("province", "Province", false)],
    create: { label: "Register farm", path: "/farms/register", perm: "manage", when: (c) => c.canSell, fields: [{ name: "display_name", label: "Farm name", required: true }, province("province", "Province"), { name: "district", label: "District", required: true }, { name: "commune", label: "Commune", required: true }] },
    actions: [{ key: "publish", label: "Publish", path: "/farms/{id}/publish", when: (r, c) => !r.published_at && r.organization_id === c.orgId, fields: [{ name: "public_area", label: "Area shown to buyers", hint: "Leave empty to show commune and province only" }] }],
    links: [{ label: "Plots", href: (r) => `/far/plots?farm_id=${r.id}`, when: (r) => !!r.organization_id }, { label: "Pickup locations", href: (r) => `/far/locations?farm_id=${r.id}`, when: (r) => !!r.organization_id }, { label: "Seasons", href: (r) => `/crp/seasons?farm_id=${r.id}`, module: "seasons" }],
  },
  "far/plots": {
    title: "Plots", purpose: "Plot areas and unique block codes on each farm.", api: "/plots", module: "farms", search: true, name: (r) => `${r.farm_label} ${r.plot_code}`,
    cols: [{ key: "plot_code", label: "Plot", sort: true }, { key: "farm_label", label: "Farm" }, { key: "area_ha", label: "Area (ha)", type: "number", sort: true }, { key: "land_ref", label: "Land document", detail: true }, { key: "active", label: "Active", type: "bool" }],
    create: { label: "Register plot", path: "/plots/register", perm: "manage", when: (c) => c.canSell, fields: [{ name: "farm_id", label: "Farm", type: "ref", ref: MY_FARMS, required: true }, { name: "plot_code", label: "Plot code", required: true, hint: "Unique on the farm, for example P01" }, { name: "area_ha", label: "Area (ha)", type: "number", required: true }, { name: "land_ref", label: "Land document" }] },
    actions: [{ key: "retire", label: "Retire", path: "/plots/{id}/retire", fields: [NOTE], tone: "danger", when: (r) => r.active }],
    links: [{ label: "Seasons", href: (r) => `/crp/seasons?plot_id=${r.id}`, module: "seasons" }],
  },
  "far/locations": {
    title: "Pickup locations", purpose: "Exact pins are private and shared only with a trade partner.", api: "/locations", module: "farms", search: true, name: (r) => r.farm_label,
    cols: [
      { key: "farm_label", label: "Farm" }, { key: "latitude", label: "Latitude" }, { key: "longitude", label: "Longitude" }, { key: "instructions", label: "Landmark and directions" },
      { key: "verified_at", label: "Checked", type: "datetime" }, { key: "permitted_from", label: "Access from", type: "datetime", detail: true }, { key: "consent_ref", label: "Consent evidence", type: "evidence", detail: true },
    ],
    create: {
      label: "Add location", when: (c) => c.canSell,
      fields: [
        { name: "farm_id", label: "Farm", type: "ref", ref: MY_FARMS, required: true }, { name: "pin", label: "Place on the map", type: "pin" }, { name: "latitude", label: "Latitude", type: "number", required: true }, { name: "longitude", label: "Longitude", type: "number", required: true },
        { name: "instructions", label: "Landmark and directions", type: "textarea" }, { name: "permitted_from", label: "Access from", type: "datetime" }, { name: "consent_ref", label: "Consent evidence", type: "evidence" },
      ],
    },
    actions: [
      { key: "verify", label: "Confirm pin", path: "/locations/{id}/verify", when: (r) => !r.verified_at && "row_version" in r },
      { key: "share", label: "Share", path: "/locations/{id}/share", when: (r, c) => !!r.verified_at && c.canSell, fields: [{ name: "organization_id", label: "Trade partner", type: "ref", ref: ORGS, required: true }], note: "The partner needs a live hold or order with you." },
      { key: "edit", label: "Edit", perm: "update", path: "/locations/{id}", edit: true, tone: "outline", when: (r, c) => c.canSell && "row_version" in r, fields: [{ name: "pin", label: "Place on the map", type: "pin" }, { name: "latitude", label: "Latitude", type: "number" }, { name: "longitude", label: "Longitude", type: "number" }, { name: "instructions", label: "Landmark and directions", type: "textarea" }, { name: "consent_ref", label: "Consent evidence", type: "evidence" }] },
    ],
  },
  "far/certifications": {
    title: "Certificates", purpose: "A reviewed certificate puts a badge with its end date on the lots of one farm and crop.", api: "/certifications", module: "listings", search: true, name: (r) => `${r.scheme} · ${r.certificate_no}`,
    cols: [
      { key: "doc_no", label: "Number", sort: true }, { key: "scheme", label: "Certificate" }, { key: "certificate_no", label: "Certificate number" }, { key: "farm_label", label: "Farm" }, { key: "crop_label", label: "Crop" }, { key: "issuer", label: "Issued by", detail: true },
      { key: "valid_from", label: "Valid from", type: "date", detail: true }, { key: "valid_until", label: "Valid until", type: "date", sort: true }, { key: "status", label: "Status", type: "status" },
      { key: "submitted_by_label", label: "Submitted by", detail: true }, { key: "review_by_label", label: "Reviewed by", detail: true }, { key: "reason", label: "Reason", detail: true }, { key: "evidence_ref", label: "Evidence", type: "evidence", detail: true },
    ],
    filters: [status("SUBMITTED", "APPROVED", "REJECTED", "REVOKED", "EXPIRED")],
    create: {
      label: "Submit certificate", when: (c) => c.canSell,
      fields: [
        { name: "farm_id", label: "Farm", type: "ref", ref: MY_FARMS, required: true }, { name: "crop_id", label: "Crop", type: "ref", ref: CROPS, required: true },
        { name: "scheme", label: "Certificate", required: true, hint: "For example: CamGAP or organic" }, { name: "certificate_no", label: "Certificate number", required: true }, { name: "issuer", label: "Issued by", required: true },
        { name: "valid_from", label: "Valid from", type: "date", required: true }, { name: "valid_until", label: "Valid until", type: "date", required: true }, { name: "evidence_ref", label: "Photo or PDF of the certificate", type: "evidence", required: true },
      ],
    },
    actions: [
      { key: "approve", label: "Approve", path: "/certifications/{id}/decide", fixed: { decision: "APPROVE" }, when: (r, c) => r.status === "SUBMITTED" && c.reviewer && r.submitted_by !== c.userId, note: "Check the number, the farm, the crop and the end date against the file first." },
      { key: "reject", label: "Reject", path: "/certifications/{id}/decide", fixed: { decision: "REJECT" }, fields: [REASON], tone: "danger", when: (r, c) => r.status === "SUBMITTED" && c.reviewer && r.submitted_by !== c.userId },
      { key: "revoke", label: "Remove badge", path: "/certifications/{id}/revoke", fields: [REASON], tone: "danger", when: (r, c) => r.status === "APPROVED" && c.reviewer && r.submitted_by !== c.userId },
    ],
  },
  "far/mandates": {
    title: "Cooperative mandates", purpose: "What a cooperative may sell for a farm, how much and until when.", api: "/mandates", module: "farms", name: (r) => `${r.farm_label} → ${r.agent_label}`,
    cols: [
      { key: "farm_label", label: "Farm" }, { key: "agent_label", label: "Cooperative" }, { key: "crop_scope_label", label: "Crops" }, { key: "starts_on", label: "From", type: "date", sort: true }, { key: "ends_on", label: "To", type: "date", sort: true },
      { key: "max_quantity", label: "Quantity limit", type: "kg" }, { key: "state", label: "Status", type: "status" }, { key: "proposed_by_org_label", label: "Proposed by", detail: true }, { key: "revoke_reason", label: "Reason", detail: true },
    ],
    create: {
      label: "Propose mandate", when: (c) => c.canSell,
      fields: [
        { name: "farm_id", label: "Farm", type: "ref", ref: { path: "/farms", label: (r) => `${r.display_name}, ${r.commune}`, keep: (r, c) => c.orgKind === "COOPERATIVE" || r.organization_id === c.orgId }, required: true },
        { name: "agent_id", label: "Cooperative", type: "ref", ref: { path: "/organizations", params: { kind: "COOPERATIVE" }, label: (r) => r.name_en }, required: true },
        { name: "crop_scope", label: "Crops", type: "refs", ref: CROPS, required: true }, { name: "starts_on", label: "From", type: "date", required: true, default: () => localDay() }, { name: "ends_on", label: "To", type: "date", required: true },
        { name: "max_quantity", to: "limits.max_quantity", label: "Quantity limit (kg)", type: "number" },
      ],
    },
    actions: [
      { key: "approve", label: "Approve", path: "/mandates/{id}/approve", when: (r) => r.can_approve },
      { key: "revoke", label: "Revoke", path: "/mandates/{id}/revoke", fields: [REASON], tone: "danger", when: (r, c) => c.canSell && ["PROPOSED", "SCHEDULED", "ACTIVE"].includes(r.state), note: "New sales stop. Orders already agreed stay valid." },
    ],
  },
  // ------------------------------------------------ M03 seasons
  "crp/crops": {
    title: "Crops", purpose: "Bilingual products, varieties and grades.", api: "/crops", module: "seasons", search: true, name: (r) => `${r.name_en} ${r.variety}`,
    cols: [{ key: "name_en", label: "Crop", sort: true }, { key: "name_km", label: "Khmer name" }, { key: "variety", label: "Variety", sort: true }, { key: "base_unit", label: "Unit" }, { key: "grade_scheme", label: "Grades", type: "grades" }, { key: "state", label: "Status", type: "status" }],
    create: { label: "New crop", fields: [{ name: "name_en", label: "Name (EN)", required: true }, { name: "name_km", label: "Name (KM)", required: true }, { name: "variety", label: "Variety", required: true }, { name: "grade_scheme", label: "Grades", type: "grades", required: true, default: "A: \nB: ", hint: "One per line, for example A: Export, uniform size" }] },
    actions: [
      { key: "publish", label: "Publish", path: "/crops/{id}/publish", when: (r, c) => r.state === "DRAFT" && own(r, c) },
      { key: "edit", label: "Edit", perm: "update", path: "/crops/{id}", edit: true, tone: "outline", when: (r, c) => r.state === "DRAFT" && own(r, c), fields: [{ name: "name_en", label: "Name (EN)", required: true }, { name: "name_km", label: "Name (KM)", required: true }, { name: "variety", label: "Variety", required: true }, { name: "grade_scheme", label: "Grades", type: "grades" }] },
      { key: "retire", label: "Retire", path: "/crops/{id}/retire", fields: [NOTE], tone: "danger", when: (r, c) => r.state === "PUBLISHED" && own(r, c) },
    ],
  },
  "crp/seasons": {
    title: "Seasons", purpose: "One growing season on one plot.", api: "/seasons", module: "seasons", search: true, name: (r) => `${r.doc_no} · ${r.crop_label}`,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "crop_label", label: "Crop" }, { key: "farm_label", label: "Farm" }, { key: "plot_label", label: "Plot" }, { key: "planted_on", label: "Planted", type: "date", sort: true }, { key: "area_ha", label: "Area (ha)", type: "number" }, { key: "owner_label", label: "Grower", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("OPEN", "HARVESTING", "CLOSED")],
    create: {
      label: "Open season", path: "/seasons/open", perm: "manage", when: (c) => c.canSell,
      fields: [{ name: "plot_id", label: "Plot", type: "ref", ref: { path: "/plots", label: (r) => `${r.farm_label} ${r.plot_code} (${r.area_ha} ha)`, keep: (r) => r.active }, required: true }, { name: "crop_id", label: "Crop", type: "ref", ref: CROPS, required: true }, { name: "planted_on", label: "Planted", type: "date", required: true }, { name: "area_ha", label: "Area (ha)", type: "number", required: true }],
    },
    actions: [{ key: "close", label: "Close season", path: "/seasons/{id}/close", tone: "outline", fields: [NOTE], when: (r) => r.status === "HARVESTING" && !!r.plot_id, note: "All promises must be fulfilled and the final yield recorded." }],
    links: [{ label: "Field updates", href: (r) => `/crp/observations?season_id=${r.id}` }, { label: "Milestones", href: (r) => `/crp/milestones?season_id=${r.id}`, when: (r) => !!r.plot_id }, { label: "Forecasts", href: (r) => `/hvt/forecasts?season_id=${r.id}`, module: "forecasts" }, { label: "Lots", href: (r) => `/lot/lots?season_id=${r.id}`, module: "lots", when: (r) => !!r.plot_id }],
  },
  "crp/observations": {
    title: "Field updates", purpose: "Dated crop progress. Corrections keep the first entry.", api: "/observations", module: "seasons", search: true, noHistory: true, name: (r) => `${r.season_label} · ${humanize(r.stage)}`,
    cols: [{ key: "observed_on", label: "Observed on", type: "date", sort: true }, { key: "season_label", label: "Season" }, { key: "stage", label: "Growth stage", type: "code" }, { key: "note", label: "Note" }, { key: "actor_label", label: "Recorded by" }, { key: "corrected", label: "Corrected later", type: "bool" }, { key: "submitted_at", label: "Entered", type: "datetime", detail: true }, { key: "photo_ref", label: "Photo", type: "evidence", detail: true }],
    filters: [{ name: "stage", label: "Growth stage", type: "select", options: STAGE_FIELDS[0].options }],
    create: { label: "Record update", path: "/observations/record", perm: "manage", offline: true, when: (c) => c.canSell, fields: [{ name: "season_id", label: "Season", type: "ref", ref: MY_SEASONS, required: true }, ...STAGE_FIELDS, { name: "note", label: "Note", type: "textarea" }, { name: "photo_ref", label: "Photo", type: "evidence" }] },
    actions: [{ key: "correct", label: "Correct", path: "/observations/{id}/correct", tone: "outline", when: (r, c) => !r.corrected && c.canSell, fields: [...STAGE_FIELDS, { name: "note", label: "Why it changes", type: "textarea", required: true }] }],
  },
  "crp/milestones": {
    title: "Milestones", purpose: "Reminders for forecast reviews, picking and field tasks.", api: "/milestones", module: "seasons", search: true, name: (r) => `${humanize(r.kind)} · ${r.season_label}`,
    cols: [{ key: "target_on", label: "Due", type: "date", sort: true }, { key: "kind", label: "Reminder", type: "code" }, { key: "season_label", label: "Season" }, { key: "owner_label", label: "Owner" }, { key: "completed_at", label: "Completed", type: "datetime" }, { key: "state", label: "Status", type: "status" }],
    filters: [{ name: "kind", label: "Reminder", type: "select", options: MILESTONES }],
    create: { label: "New milestone", when: (c) => c.canSell, fields: [{ name: "season_id", label: "Season", type: "ref", ref: MY_SEASONS, required: true }, { name: "kind", label: "Reminder", type: "select", options: MILESTONES, required: true, default: "FORECAST_REVIEW" }, { name: "target_on", label: "Due", type: "date", required: true }] },
    actions: [
      { key: "complete", label: "Mark done", path: "/milestones/{id}/complete", when: (r) => !r.completed_at },
      { key: "schedule", label: "Reschedule", path: "/milestones/{id}/schedule", tone: "outline", when: (r) => !r.completed_at, fields: [{ name: "target_on", label: "Due", type: "date", required: true }] },
    ],
  },
  // ------------------------------------------------ M04 forecasts
  "hvt/forecasts": {
    title: "Harvest forecasts", purpose: "The farmer's expected quantity and harvest window, by revision.", api: "/forecasts", module: "forecasts", search: true, name: (r) => `${r.doc_no} · ${r.crop_label}`,
    cols: [
      { key: "doc_no", label: "Number" }, { key: "crop_label", label: "Crop" }, { key: "revision", label: "Revision", type: "number", sort: true }, { key: "start_on", label: "Harvest from", type: "date", sort: true }, { key: "end_on", label: "Harvest to", type: "date", sort: true },
      { key: "estimate", label: "Expected", type: "kg", sort: true }, { key: "reserve_rate", label: "Safety reserve", type: "percent", detail: true }, { key: "capacity", label: "Sellable", type: "kg" }, { key: "ready", label: "Ready", type: "bool" }, { key: "needs_update", label: "Needs update", type: "bool", detail: true },
      { key: "method_notes", label: "How this was estimated", detail: true }, { key: "season_label", label: "Season", detail: true }, AS_ENTERED, { key: "status", label: "Status", type: "status" },
    ],
    filters: [status("DRAFT", "PUBLISHED", "SUPERSEDED", "WITHDRAWN")],
    create: { label: "New forecast", when: (c) => c.canSell, fields: [{ name: "season_id", label: "Season", type: "ref", ref: MY_SEASONS, required: true }, ...FORECAST_FIELDS] },
    actions: [
      { key: "publish", label: "Confirm and publish", path: "/forecasts/{id}/publish", when: (r) => r.status === "DRAFT" && "reserve_rate" in r, note: "Publishing opens this quantity for sale." },
      { key: "edit", label: "Edit", perm: "update", path: "/forecasts/{id}", edit: true, tone: "outline", when: (r) => r.status === "DRAFT" && "reserve_rate" in r, fields: FORECAST_FIELDS },
      { key: "revise", label: "Revise", path: "/forecasts/{id}/revise", when: (r) => r.status === "PUBLISHED" && "reserve_rate" in r, fields: FORECAST_FIELDS, edit: true, method: "POST", note: "Buyers with holds, orders or a watchlist are told the old and new dates." },
    ],
    links: [{ label: "Harvest bulletin (PDF)", href: (r) => `/forecasts/${r.id}/bulletin`, download: "bulletin.pdf", when: (r) => r.status === "PUBLISHED" }, { label: "Announce readiness", href: (r) => `/hvt/readiness?create=1&forecast_id=${r.id}`, perm: "create", when: (r, c) => c.canSell && r.status === "PUBLISHED" && !r.ready && "reserve_rate" in r }, { label: "Supply pool", href: (r) => `/hvt/supply-pools?season_id=${r.season_id}` }],
  },
  "hvt/supply-pools": {
    title: "Supply pools", purpose: "One shared quantity behind every listing of a season.", api: "/supply-pools", module: "forecasts", search: true, name: (r) => r.code,
    cols: [
      { key: "code", label: "Number", sort: true }, { key: "season_label", label: "Season" }, { key: "phase", label: "Based on", type: "status" }, { key: "cap", label: "Limit", type: "kg", sort: true }, { key: "held", label: "On hold", type: "kg" }, { key: "committed", label: "Ordered", type: "kg" },
      { key: "blocked", label: "Blocked", type: "kg", detail: true }, { key: "consumed", label: "Delivered", type: "kg", detail: true }, { key: "available", label: "Available", type: "kg" }, { key: "at_risk", label: "At risk", type: "kg", detail: true }, { key: "physical_free", label: "Measured stock free", type: "kg", detail: true }, { key: "frozen", label: "Frozen", type: "bool" },
    ],
    filters: [{ name: "phase", label: "Based on", type: "select", options: opts("FORECAST", "FINAL") }],
    actions: [
      { key: "calculate", label: "Recalculate", path: "/supply-pools/{id}/calculate", tone: "outline", fixed: { final: false }, when: (r) => "cap" in r && r.phase !== "FINAL" },
      { key: "final", label: "Record final yield", path: "/supply-pools/{id}/calculate", fixed: { final: true }, fields: [{ name: "final_net_yield", label: "Final net yield (kg)", type: "number", hint: "Leave empty to use the weighed lots" }], when: (r) => "cap" in r && r.phase !== "FINAL", note: "Picking ends. The measured yield replaces the forecast." },
      { key: "blocked", label: "Block quantity", perm: "update", path: "/supply-pools/{id}", edit: true, tone: "outline", fields: [{ name: "blocked", label: "Blocked (kg)", type: "number", required: true }], when: (r) => "cap" in r },
      { key: "freeze", label: "Freeze sales", path: "/supply-pools/{id}/freeze", fixed: { frozen: true }, fields: [REASON], tone: "danger", when: (r) => "cap" in r && !r.frozen },
      { key: "unfreeze", label: "Resume sales", path: "/supply-pools/{id}/freeze", fixed: { frozen: false }, when: (r) => "cap" in r && r.frozen },
    ],
    links: [{ label: "Listings", href: (r) => `/mkt/listings?pool_id=${r.id}`, module: "listings" }, { label: "Reservations", href: (r) => `/res/reservations?pool_id=${r.id}`, module: "orders" }],
  },
  "hvt/shortfalls": {
    title: "Shortfalls", purpose: "Promises at risk. Only the buyer can accept less.", api: "/shortfalls", module: "forecasts", search: true, name: (r) => r.doc_no,
    cols: [
      { key: "doc_no", label: "Number" }, { key: "order_label", label: "Order" }, { key: "promised", label: "Promised", type: "kg" }, { key: "deficit", label: "Missing", type: "kg", sort: true }, { key: "proposed_quantity", label: "Proposed quantity", type: "kg" },
      { key: "proposed_window", label: "Proposed delivery", detail: true }, { key: "decision", label: "Decision", type: "code" }, { key: "due_at", label: "Answer by", type: "datetime", sort: true }, { key: "status", label: "Status", type: "status" },
    ],
    filters: [status("OPEN", "PROPOSED", "DISPUTED", "RESOLVED")],
    create: { label: "Open review", path: "/shortfalls/open", perm: "manage", when: (c) => c.canSell, fields: [{ name: "pool_id", label: "Supply pool", type: "ref", ref: MY_POOLS, required: true }, { name: "order_id", label: "Order", type: "ref", ref: MY_ORDERS, required: true }, { name: "deficit", label: "Missing (kg)", type: "number" }] },
    actions: [
      { key: "propose", label: "Propose a change", path: "/shortfalls/{id}/resolve", fixed: { action: "PROPOSE" }, when: (r) => r.my_side === "SELLER" && ["OPEN", "PROPOSED", "DISPUTED"].includes(r.status), fields: [{ name: "quantity", to: "proposal.quantity", label: "Quantity (kg)", type: "number", required: true }, { name: "deliver_from", to: "proposal.deliver_from", label: "Deliver from", type: "date" }, { name: "deliver_to", to: "proposal.deliver_to", label: "Deliver to", type: "date" }, { name: "pnote", to: "proposal.note", label: "Note", type: "textarea" }] },
      { key: "accept", label: "Accept proposal", path: "/shortfalls/{id}/resolve", fixed: { action: "ACCEPT" }, when: (r) => r.my_side === "BUYER" && r.status === "PROPOSED", note: "The order changes to the proposed quantity." },
      { key: "dispute", label: "Refuse", path: "/shortfalls/{id}/resolve", fixed: { action: "DISPUTE" }, fields: [{ ...NOTE, required: true }], tone: "danger", when: (r) => r.my_side === "BUYER" && r.status === "PROPOSED" },
      { key: "withdraw", label: "Keep the original promise", path: "/shortfalls/{id}/resolve", fixed: { action: "WITHDRAW" }, tone: "outline", when: (r) => r.my_side === "SELLER" && r.status !== "RESOLVED" },
    ],
    links: [{ label: "Order", href: (r) => `/res/orders?open=${r.order_id}`, module: "orders" }],
  },
  "hvt/readiness": {
    title: "Harvest readiness", purpose: "Buyers are told only after the farmer confirms.", api: "/readiness", module: "forecasts", name: (r) => r.forecast_label,
    cols: [{ key: "forecast_label", label: "Forecast" }, { key: "available_on", label: "Ready on", type: "date", sort: true }, { key: "confirmed_by_label", label: "Confirmed by", detail: true }, { key: "confirmed_at", label: "Confirmed", type: "datetime", sort: true }, { key: "evidence_ref", label: "Evidence", type: "evidence", detail: true }, { key: "withdraw_reason", label: "Reason", detail: true }, { key: "state", label: "Status", type: "status" }],
    create: { label: "Announce readiness", when: (c) => c.canSell, fields: [{ name: "forecast_id", label: "Forecast", type: "ref", ref: MY_FORECASTS, required: true }, { name: "available_on", label: "Ready on", type: "date", required: true, default: () => localDay() }, { name: "evidence_ref", label: "Evidence", type: "evidence" }] },
    actions: [
      { key: "confirm", label: "Confirm ready", path: "/readiness/{id}/confirm", when: (r) => r.state === "PENDING" && "confirmed_by" in r, note: "Buyers with orders or a watchlist are notified." },
      { key: "withdraw", label: "Withdraw", path: "/readiness/{id}/withdraw", fields: [REASON], tone: "danger", when: (r) => r.state !== "WITHDRAWN" && "confirmed_by" in r, note: "Notified buyers receive a correction." },
    ],
  },
  // ------------------------------------------------ M05 listings
  "mkt/listings": {
    title: "Listings", purpose: "Produce for sale, before or after harvest.", api: "/listings", module: "listings", search: true, name: (r) => r.headline,
    cols: [
      { key: "doc_no", label: "Number", sort: true }, { key: "headline", label: "Headline" }, { key: "crop_label", label: "Crop", detail: true }, { key: "seller_label", label: "Seller" }, { key: "seller_stars", label: "Seller rating", type: "number", detail: true }, { key: "seller_reviews", label: "Reviews", type: "number", detail: true }, { key: "mode", label: "Sale type", type: "code" }, { key: "stage", label: "Harvest stage", type: "status" }, { key: "grade", label: "Grade" },
      { key: "rate", label: "Price per kg", type: "money", sort: true }, { key: "available", label: "Available", type: "kg" }, { key: "minimum", label: "Minimum order", type: "kg", detail: true }, { key: "step", label: "Order step", type: "kg", detail: true }, { key: "harvest_from", label: "Harvest from", type: "date" }, { key: "harvest_to", label: "Harvest to", type: "date", detail: true },
      { key: "farm_name", label: "Farm", detail: true }, { key: "public_area", label: "Area", detail: true }, { key: "fulfillment", label: "Collection or delivery", type: "tags", detail: true }, { key: "notes", label: "Terms and notes", detail: true }, { key: "expires_at", label: "Listing ends", type: "datetime", detail: true }, { key: "photos", label: "Photos", type: "photo", detail: true }, AS_ENTERED, { key: "status", label: "Status", type: "status" },
    ],
    filters: [status("DRAFT", "PUBLISHED", "PAUSED", "CLOSED", "EXPIRED"), { name: "mode", label: "Sale type", type: "select", options: opts("FORWARD", "READY") }],
    create: { label: "New listing", when: (c) => c.canSell, fields: [{ name: "pool_id", label: "Supply pool", type: "ref", ref: MY_POOLS, required: true }, ...LISTING_FIELDS] },
    actions: [
      { key: "publish", label: "Publish", path: "/listings/{id}/publish", when: (r) => r.is_mine && ["DRAFT", "PAUSED"].includes(r.status) },
      { key: "edit", label: "Edit", perm: "update", path: "/listings/{id}", edit: true, tone: "outline", when: (r) => r.is_mine && ["DRAFT", "PAUSED"].includes(r.status), fields: LISTING_FIELDS },
      { key: "pause", label: "Pause", path: "/listings/{id}/pause", tone: "outline", fields: [NOTE], when: (r, c) => r.status === "PUBLISHED" && (r.is_mine || c.reviewer), note: "New holds stop. Orders are not affected." },
    ],
    links: [
      { label: "Reserve", href: (r) => `/res/reservations?create=1&listing_id=${r.id}`, module: "orders", perm: "create", when: (r) => !r.is_mine && r.status === "PUBLISHED" },
      { label: "Make an offer", href: (r) => `/neg/offers?create=1&listing_id=${r.id}`, module: "negotiations", perm: "create", when: (r) => !r.is_mine && r.status === "PUBLISHED" },
      { label: "Add photo", href: (r) => `/mkt/listing-media?create=1&listing_id=${r.id}`, perm: "manage", when: (r) => r.is_mine },
      { label: "Open auction", href: (r) => `/neg/auctions?create=1&listing_id=${r.id}`, module: "negotiations", perm: "manage", when: (r) => r.is_mine && r.status === "PUBLISHED" },
    ],
  },
  "mkt/listing-media": {
    title: "Listing photos", purpose: "Every photo carries the date it was taken.", api: "/listing-media", module: "listings", search: true, name: (r) => r.caption,
    cols: [{ key: "id", label: "Photo", type: "photo" }, { key: "caption", label: "Caption" }, { key: "listing_label", label: "Listing" }, { key: "taken_on", label: "Taken on", type: "date", sort: true }, { key: "checksum", label: "Checksum", detail: true }, { key: "visibility", label: "Visibility", type: "status" }],
    create: { label: "Upload photo", path: "/listing-media/upload", perm: "manage", form: true, when: (c) => c.canSell, fields: [{ name: "listing_id", label: "Listing", type: "ref", ref: MY_LISTINGS, required: true }, { name: "file", label: "Photo (JPG or PNG)", type: "file", required: true }, { name: "taken_on", label: "Taken on", type: "date", required: true, default: () => localDay() }, { name: "caption", label: "Caption", required: true }] },
    actions: [{ key: "remove", label: "Remove", path: "/listing-media/{id}/remove", fields: [REASON], tone: "danger", when: (r, c) => r.visibility === "PUBLIC" && (own(r, c) || c.reviewer) }],
  },
  "mkt/searches": {
    title: "Saved searches", purpose: "Your recent searches. Open one to run it again.", api: "/searches", module: "listings", name: (r) => `${r.result_count}`,
    cols: [{ key: "searched_at", label: "Searched", type: "datetime", sort: true }, { key: "filters", label: "Filters", type: "filters" }, { key: "sort_order", label: "Order by" }, { key: "result_count", label: "Results", type: "number" }],
    links: [{ label: "Run again", href: (r) => `/mkt/workspace?search=${r.id}` }],
  },
  "mkt/watchlists": {
    title: "Watchlists", purpose: "Get an alert when matching produce is listed or its harvest date moves.", api: "/watchlists", module: "listings", name: (r) => r.crop_label,
    cols: [{ key: "crop_label", label: "Crop" }, { key: "area", label: "Provinces", type: "tags" }, { key: "earliest", label: "From", type: "date", sort: true }, { key: "latest", label: "To", type: "date", sort: true }, { key: "min_qty", label: "Minimum quantity", type: "kg" }, { key: "max_price", label: "Highest price per kg", type: "money" }, { key: "subscribed", label: "Alerts on", type: "bool" }],
    create: {
      label: "New watchlist",
      fields: [{ name: "crop_id", label: "Crop", type: "ref", ref: CROPS, required: true }, { name: "area", label: "Provinces", type: "refs", options: PROVINCES.map((p) => ({ value: p, label: p })), hint: "Choose none for all provinces" }, { name: "earliest", label: "From", type: "date", required: true, default: () => localDay() }, { name: "latest", label: "To", type: "date", required: true, default: () => localDay(90) }, { name: "min_qty", label: "Minimum quantity (kg)", type: "number", required: true, default: "500" }, { name: "max_price", label: "Highest price per kg", type: "number" }, CURRENCY],
    },
    actions: [
      { key: "unsubscribe", label: "Stop alerts", path: "/watchlists/{id}/unsubscribe", tone: "outline", when: (r) => r.subscribed },
      { key: "subscribe", label: "Resume alerts", path: "/watchlists/{id}/subscribe", when: (r) => !r.subscribed },
      { key: "edit", label: "Edit", perm: "create", path: "/watchlists/{id}", edit: true, tone: "outline", fields: [{ name: "earliest", label: "From", type: "date", required: true }, { name: "latest", label: "To", type: "date", required: true }, { name: "min_qty", label: "Minimum quantity (kg)", type: "number", required: true }, { name: "max_price", label: "Highest price per kg", type: "number" }] },
    ],
  },
  // ------------------------------------------------ M06 demand and prices
  "src/requests": {
    title: "Buyer requests", purpose: "What buyers need, how much and when.", api: "/requests", module: "demand", search: true, name: (r) => `${r.doc_no} · ${r.crop_label}`,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "crop_label", label: "Crop" }, { key: "buyer_label", label: "Buyer" }, { key: "grade", label: "Grade" }, { key: "quantity", label: "Quantity", type: "kg", sort: true }, { key: "filled_quantity", label: "Filled", type: "kg" }, { key: "required_on", label: "Needed on", type: "date", sort: true }, { key: "location", label: "Delivery place" }, { key: "budget", label: "Highest price per kg", type: "money", detail: true }, AS_ENTERED, { key: "status", label: "Status", type: "status" }],
    filters: [status("DRAFT", "PUBLISHED", "CLOSED")],
    create: { label: "New request", fields: [{ name: "crop_id", label: "Crop", type: "ref", ref: CROPS, required: true }, ...REQUEST_FIELDS] },
    actions: [
      { key: "publish", label: "Publish", path: "/requests/{id}/publish", when: (r, c) => r.status === "DRAFT" && r.buyer_id === c.orgId },
      { key: "match", label: "Find matching supply", path: "/matches/generate", fixed: (r) => ({ request_id: r.id }), when: (r, c) => r.status === "PUBLISHED" && r.buyer_id === c.orgId, then: (_, r) => `/src/matches?request_id=${r.id}` },
      { key: "edit", label: "Edit", perm: "update", path: "/requests/{id}", edit: true, tone: "outline", when: (r, c) => r.status === "DRAFT" && r.buyer_id === c.orgId, fields: REQUEST_FIELDS },
      { key: "close", label: "Close request", path: "/requests/{id}/close", tone: "outline", fields: [NOTE], when: (r, c) => r.status === "PUBLISHED" && r.buyer_id === c.orgId },
    ],
  },
  "src/matches": {
    title: "Matches", purpose: "Why each listing fits your request: product, quantity and timing.", api: "/matches", module: "demand", name: (r) => r.listing_label,
    cols: [{ key: "listing_label", label: "Listing" }, { key: "request_label", label: "Request" }, { key: "score", label: "Match", type: "percent", sort: true }, { key: "reasons", label: "Why it matches", type: "reasons" }, { key: "matched_at", label: "Found", type: "datetime", sort: true, detail: true }],
    create: { label: "Find matches", path: "/matches/generate", perm: "manage", when: (c) => !c.canSell, fields: [{ name: "request_id", label: "Request", type: "ref", ref: MY_REQUESTS, required: true }] },
    actions: [{ key: "dismiss", label: "Dismiss", path: "/matches/{id}/dismiss", tone: "outline" }],
    links: [{ label: "Make an offer", href: (r) => `/neg/offers?create=1&listing_id=${r.listing_id}&request_id=${r.request_id}`, module: "negotiations", perm: "create" }, { label: "Listing", href: (r) => `/mkt/listings?open=${r.listing_id}`, module: "listings" }],
  },
  "src/price-samples": {
    title: "Price samples", purpose: "Market prices with date, place and source. A moderator checks each one.", api: "/price-samples", module: "demand", search: true, name: (r) => `${r.crop_label} · ${r.market}`,
    cols: [{ key: "observed_on", label: "Observed on", type: "date", sort: true }, { key: "crop_label", label: "Crop" }, { key: "area", label: "Province" }, { key: "market", label: "Market" }, { key: "grade", label: "Grade" }, { key: "amount", label: "Price per unit", type: "money", sort: true }, { key: "unit", label: "Unit" }, { key: "per_kg", label: "Price per kg", type: "money" }, { key: "source", label: "Source", detail: true }, { key: "verified_by_label", label: "Reviewed by", detail: true }, { key: "review_note", label: "Review note", detail: true }, { key: "review_state", label: "Status", type: "status" }],
    filters: [{ name: "review_state", label: "Status", type: "select", options: opts("DRAFT", "SUBMITTED", "APPROVED", "REJECTED") }],
    create: { label: "Add price sample", fields: [{ name: "crop_id", label: "Crop", type: "ref", ref: CROPS, required: true }, ...SAMPLE_FIELDS] },
    actions: [
      { key: "submit", label: "Submit for review", path: "/price-samples/{id}/submit", when: (r, c) => r.review_state === "DRAFT" && own(r, c) },
      { key: "edit", label: "Edit", perm: "update", path: "/price-samples/{id}", edit: true, tone: "outline", when: (r, c) => r.review_state === "DRAFT" && own(r, c), fields: SAMPLE_FIELDS },
      { key: "approve", label: "Approve", path: "/price-samples/{id}/approve", fixed: { decision: "APPROVE" }, when: (r, c) => r.review_state === "SUBMITTED" && c.reviewer && r.created_by !== c.userId, fields: [{ name: "conversion_factor", label: "Kilograms per unit", type: "number", hint: "Only for local units such as crate" }, NOTE] },
      { key: "reject", label: "Reject", path: "/price-samples/{id}/approve", fixed: { decision: "REJECT" }, fields: [{ ...NOTE, label: "Reason", required: true }], tone: "danger", when: (r, c) => r.review_state === "SUBMITTED" && c.reviewer && r.created_by !== c.userId },
    ],
  },
  "src/price-bulletins": {
    title: "Price bulletins", purpose: "Median of at least three approved samples from the last week.", api: "/price-bulletins", module: "demand", search: true, name: (r) => `${r.crop_label} · ${r.area}`,
    cols: [{ key: "period_on", label: "Date", type: "date", sort: true }, { key: "crop_label", label: "Crop" }, { key: "area", label: "Province" }, { key: "grade", label: "Grade" }, { key: "median", label: "Median per kg", type: "money" }, { key: "sample_count", label: "Samples", type: "number" }, { key: "evidence", label: "Evidence", type: "status" }, { key: "published_at", label: "Published", type: "datetime" }],
    create: { label: "Calculate bulletin", path: "/price-bulletins/generate", perm: "manage", when: (c) => c.reviewer, fields: [{ name: "crop_id", label: "Crop", type: "ref", ref: CROPS, required: true }, province("area", "Province"), { name: "grade", label: "Grade", required: true, default: "A" }, CURRENCY] },
    actions: [{ key: "publish", label: "Publish", path: "/price-bulletins/{id}/publish", when: (r, c) => !r.published_at && c.reviewer }],
  },
  // ------------------------------------------------ M07 negotiation
  "neg/offers": {
    title: "Offers", purpose: "Private price offers between one buyer and one seller.", api: "/offers", module: "negotiations", search: true, name: (r) => r.doc_no,
    cols: [
      { key: "doc_no", label: "Number" }, { key: "listing_label", label: "Listing" }, { key: "buyer_label", label: "Buyer" }, { key: "seller_label", label: "Seller", detail: true }, { key: "quantity", label: "First quantity", type: "kg", sort: true }, { key: "price", label: "First price", type: "money", sort: true },
      { key: "latest_quantity", label: "Latest quantity", type: "kg" }, { key: "latest_price", label: "Latest price", type: "money" }, { key: "latest_due", label: "Delivery date", type: "date", detail: true }, { key: "expires_at", label: "Offer ends", type: "datetime", sort: true }, { key: "my_turn", label: "Your turn", type: "bool" }, { key: "request_label", label: "Request", detail: true }, AS_ENTERED, { key: "status", label: "Status", type: "status" },
    ],
    filters: [status("DRAFT", "SUBMITTED", "ACCEPTED", "DECLINED", "EXPIRED")],
    create: { label: "New offer", fields: [{ name: "listing_id", label: "Listing", type: "ref", ref: OPEN_LISTINGS, required: true }, UNIT, { name: "quantity", label: "Quantity", type: "number", required: true }, { name: "price", label: "Price per unit", type: "number", required: true }, CURRENCY, { name: "expires_at", label: "Offer ends", type: "datetime", required: true }, { name: "request_id", label: "For request", type: "ref", ref: MY_REQUESTS }] },
    actions: [
      { key: "submit", label: "Send offer", path: "/offers/{id}/submit", when: (r, c) => r.status === "DRAFT" && r.buyer_id === c.orgId },
      { key: "accept", label: "Accept", path: (r) => ((r.latest?.revision ?? 1) > 1 ? `/counters/${r.latest.counter_id}/accept` : `/offers/${r.id}/accept`), when: (r) => r.my_turn, note: "The quantity is held for the buyer at this price.", then: (res, r) => (res.reservation_id ? `/res/reservations?open=${res.reservation_id}` : `/neg/offers?open=${r.id}`) },
      { key: "counter", label: "Counter", path: (r) => `/counters/${r.latest?.counter_id}/submit`, fields: COUNTER_FIELDS, tone: "outline", when: (r) => r.my_turn, then: (_, r) => `/neg/offers?open=${r.id}` },
      { key: "decline", label: "Decline", path: "/offers/{id}/decline", fields: [NOTE], tone: "danger", when: (r, c) => r.status === "SUBMITTED" && [r.buyer_id, r.seller_id].includes(c.orgId) },
    ],
    links: [{ label: "All revisions", href: (r) => `/neg/counters?offer_id=${r.id}&sort=revision` }, { label: "Reservation", href: (r) => `/res/reservations?open=${r.reservation_id}`, when: (r) => !!r.reservation_id, module: "orders" }],
  },
  "neg/counters": {
    title: "Counteroffers", purpose: "Every revision of the terms, never overwritten.", api: "/counters", module: "negotiations", name: (r) => `${r.offer_label} / ${r.revision}`,
    cols: [{ key: "offer_label", label: "Offer" }, { key: "revision", label: "Revision", type: "number", sort: true }, { key: "proposer_label", label: "Proposed by" }, { key: "quantity", label: "Quantity", type: "kg" }, { key: "price", label: "Price per kg", type: "money", sort: true }, { key: "due_on", label: "Delivery date", type: "date" }, { key: "expires_at", label: "Answer by", type: "datetime" }, AS_ENTERED, { key: "state", label: "Status", type: "status" }],
    actions: [
      { key: "accept", label: "Accept", path: "/counters/{id}/accept", when: (r, c) => r.state === "OPEN" && !r.mine && !!c.orgId && r.revision > 1, then: (res) => (res.reservation_id ? `/res/reservations?open=${res.reservation_id}` : "/neg/offers") },
      { key: "counter", label: "Counter", path: "/counters/{id}/submit", fields: COUNTER_FIELDS, tone: "outline", when: (r, c) => r.state === "OPEN" && !r.mine && !!c.orgId, then: (_, r) => `/neg/offers?open=${r.offer_id}` },
    ],
    links: [{ label: "Offer", href: (r) => `/neg/offers?open=${r.offer_id}` }],
  },
  "neg/auctions": {
    title: "Auctions", purpose: "Sealed bids until a fixed closing time. Best price wins, then earliest.", api: "/auctions", module: "negotiations", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number" }, { key: "listing_label", label: "Listing" }, { key: "opens_at", label: "Opens", type: "datetime", sort: true, detail: true }, { key: "closes_at", label: "Closes", type: "datetime", sort: true }, { key: "minimum_rate", label: "Lowest bid per kg", type: "money" }, { key: "increment", label: "Bid step", type: "money" }, { key: "reserve_rate", label: "Reserve price (private)", type: "money", detail: true }, { key: "bid_count", label: "Bids", type: "number" }, { key: "phase", label: "Status", type: "status" }],
    filters: [status("OPEN", "CLOSED", "AWARDED", "UNFILLED")],
    create: { label: "Open auction", path: "/auctions/open", perm: "manage", when: (c) => c.canSell, fields: [{ name: "listing_id", label: "Listing", type: "ref", ref: { ...MY_LISTINGS, params: { status: "PUBLISHED" } }, required: true }, { name: "closes_at", label: "Closes", type: "datetime", required: true, hint: "This cannot be brought forward later" }, { name: "minimum_rate", label: "Lowest bid per kg", type: "number", required: true }, { name: "increment", label: "Bid step", type: "number", required: true, default: "0.01" }, { name: "reserve_rate", label: "Reserve price (private)", type: "number" }] },
    actions: [{ key: "close", label: "Close and rank bids", path: "/auctions/{id}/close", when: (r) => r.is_mine && r.phase === "ENDED", then: (_, r) => `/neg/bids?auction_id=${r.id}&sort=rank` }],
    links: [{ label: "Place a bid", href: (r) => `/neg/bids?create=1&auction_id=${r.id}`, perm: "create", when: (r) => !r.is_mine && r.phase === "BIDDING" }, { label: "Bids", href: (r) => `/neg/bids?auction_id=${r.id}` }],
  },
  "neg/bids": {
    title: "Bids", purpose: "Buyers see only their own bids. Names open to the seller after closing.", api: "/bids", module: "negotiations", name: (r) => `${r.auction_label}`,
    cols: [{ key: "auction_label", label: "Auction" }, { key: "buyer_label", label: "Buyer" }, { key: "amount", label: "Bid per kg", type: "number", sort: true }, { key: "quantity", label: "Quantity", type: "kg" }, { key: "submitted_at", label: "Sent", type: "datetime", sort: true }, { key: "rank", label: "Rank", type: "number", sort: true }, { key: "state", label: "Status", type: "status" }],
    create: { label: "New bid", fields: [{ name: "auction_id", label: "Auction", type: "ref", ref: { path: "/auctions", params: { status: "OPEN" }, label: (r) => `${r.doc_no}, ${r.listing_label}`, keep: (r) => !r.is_mine && r.phase === "BIDDING" }, required: true }, { name: "amount", label: "Bid per kg", type: "number", required: true }, { name: "quantity", label: "Quantity (kg)", type: "number", required: true }] },
    actions: [
      { key: "submit", label: "Send bid", path: "/bids/{id}/submit", when: (r) => r.mine && r.state === "DRAFT", note: "A sent bid cannot be changed or taken back." },
      { key: "edit", label: "Edit", perm: "update", path: "/bids/{id}", edit: true, tone: "outline", when: (r) => r.mine && r.state === "DRAFT", fields: [{ name: "amount", label: "Bid per kg", type: "number", required: true }, { name: "quantity", label: "Quantity (kg)", type: "number", required: true }] },
      { key: "award", label: "Award", path: "/bids/{id}/award", when: (r) => !r.mine && !!r.rank, then: (res, r) => (res.reservation_id ? `/res/reservations?open=${res.reservation_id}` : `/neg/auctions?open=${r.auction_id}`) },
    ],
  },
  // ------------------------------------------------ M08 reservations and orders
  "res/reservations": {
    title: "Reservations", purpose: "A short hold on quantity before the order is placed.", api: "/reservations", module: "orders", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "listing_label", label: "Listing" }, { key: "buyer_label", label: "Buyer" }, { key: "seller_label", label: "Seller" }, { key: "quantity", label: "Quantity", type: "kg", sort: true }, { key: "unit_price", label: "Price per kg", type: "money" }, { key: "amount", label: "Total", type: "money" }, { key: "expires_at", label: "Hold ends", type: "datetime", sort: true }, { key: "source_kind", label: "Came from", type: "code", detail: true }, { key: "order_no", label: "Order", detail: true }, AS_ENTERED, { key: "status", label: "Status", type: "status" }],
    filters: [status("HELD", "CONFIRMED", "CONVERTED", "RELEASED", "EXPIRED")],
    create: { label: "Reserve", fields: [{ name: "listing_id", label: "Listing", type: "ref", ref: OPEN_LISTINGS, required: true }, UNIT, { name: "quantity", label: "Quantity", type: "number", required: true, hint: "The quantity is held for a few minutes while you place the order" }] },
    actions: [
      { key: "order", label: "Place order", perm: "create", path: "/orders", fixed: (r) => ({ reservation_id: r.id }), when: (r) => r.my_side === "BUYER" && ["HELD", "CONFIRMED"].includes(r.status), then: (res) => `/res/orders?open=${res.id}` },
      { key: "confirm", label: "Confirm hold", path: "/reservations/{id}/confirm", when: (r) => r.my_side === "SELLER" && r.status === "HELD", note: "A confirmed hold no longer expires." },
      { key: "edit", label: "Change quantity", perm: "update", path: "/reservations/{id}", edit: true, tone: "outline", fields: [UNIT, { name: "quantity", label: "Quantity", type: "number", required: true }], when: (r) => r.my_side === "BUYER" && r.status === "HELD" },
      { key: "reserve", label: "Reserve again", path: "/reservations/{id}/reserve", when: (r) => r.my_side === "BUYER" && ["EXPIRED", "RELEASED"].includes(r.status), then: (res) => `/res/reservations?open=${res.id}` },
      { key: "release", label: "Release", path: "/reservations/{id}/release", fields: [NOTE], tone: "danger", when: (r) => (r.my_side === "BUYER" && r.status === "HELD") || (!!r.my_side && r.status === "CONFIRMED") },
    ],
    links: [{ label: "Reservation slip (PDF)", href: (r) => `/reservations/${r.id}/slip`, download: "slip.pdf" }, { label: "Order", href: (r) => `/res/orders?open=${r.order_id}`, when: (r) => !!r.order_id }],
  },
  "res/orders": {
    title: "Orders", purpose: "Agreed quantity and price, frozen when the order is placed.", api: "/orders", module: "orders", search: true, name: (r) => r.doc_no,
    cols: [{ key: "doc_no", label: "Number", sort: true }, { key: "buyer_label", label: "Buyer" }, { key: "seller_label", label: "Seller" }, { key: "kind", label: "Kind", type: "code" }, { key: "quantity", label: "Quantity", type: "kg" }, { key: "total", label: "Total", type: "money", sort: true }, { key: "placed_at", label: "Placed", type: "datetime", sort: true }, { key: "agreement_ref", label: "Agreement", type: "evidence", detail: true }, { key: "advance_received", label: "Deposit received", type: "money", detail: true }, { key: "cancel_reason", label: "Cancellation reason", detail: true }, { key: "lines", label: "Lines", type: "lines", detail: true }, { key: "status", label: "Status", type: "status" }],
    filters: [status("PLACED", "CONFIRMED", "ALLOCATED", "DELIVERED", "SETTLED", "DISPUTED", "COMPLETED", "CANCELLED"), { name: "kind", label: "Kind", type: "select", options: opts("FORWARD", "READY", "PERSONAL") }],
    actions: [
      { key: "confirm", label: "Confirm order", path: "/orders/{id}/confirm", when: (r) => r.my_side === "SELLER" && r.status === "PLACED" },
      { key: "complete", label: "Complete", path: "/orders/{id}/complete", when: (r) => !!r.my_side && r.status === "SETTLED" },
      { key: "cancel", label: "Cancel order", path: "/orders/{id}/cancel", tone: "danger", fields: [REASON, { name: "evidence_ref", label: "Proof both sides agreed", type: "evidence", hint: "Required after the seller has confirmed" }], when: (r) => !!r.my_side && ["PLACED", "CONFIRMED"].includes(r.status) },
    ],
    links: [{ label: "Make the agreement", href: (r) => `/agr/agreements?create=1&order_id=${r.id}`, when: (r) => !!r.my_side && ["PLACED", "CONFIRMED"].includes(r.status) && !r.agreement_ref, module: "agreements", perm: "create" }, { label: "Agreement", href: (r) => `/agr/agreements?order_id=${r.id}`, module: "agreements" }, { label: "Shipments", href: (r) => `/log/shipments?order_id=${r.id}`, module: "logistics" }, { label: "Trade reconciliation", href: (r) => `/pay/workspace?order_id=${r.id}`, module: "settlement" }, { label: "Order lines", href: (r) => `/res/order-lines?order_id=${r.id}` }, { label: "Lots for this order", href: (r) => `/res/allocations?reservation_id=${r.reservation_id}`, when: (r) => ["CONFIRMED", "ALLOCATED"].includes(r.status) }],
  },
  "res/order-lines": {
    title: "Order lines", purpose: "Price and quantity per line, with every agreed change.", api: "/order-lines", module: "orders", search: true, name: (r) => `${r.order_label} / ${r.revision}`,
    cols: [{ key: "order_label", label: "Order" }, { key: "listing_label", label: "Listing" }, { key: "revision", label: "Revision", type: "number", sort: true }, { key: "qty", label: "Quantity", type: "kg", sort: true }, { key: "unit_price", label: "Price per kg", type: "money" }, { key: "amount", label: "Amount", type: "money" }, { key: "grade", label: "Grade" }, { key: "reason", label: "Reason", detail: true }, { key: "state", label: "Status", type: "status" }],
    actions: [
      { key: "adjust", label: "Propose new quantity", path: "/order-lines/{id}/adjust", tone: "outline", when: (r, c) => r.state === "CURRENT" && !!c.orgId, fields: [{ name: "quantity", label: "Quantity (kg)", type: "number", required: true }, REASON], note: "The other side must accept before anything changes." },
      { key: "accept", label: "Accept change", path: "/order-lines/{id}/adjust", fixed: { decision: "ACCEPT" }, when: (r) => r.my_turn },
      { key: "decline", label: "Decline change", path: "/order-lines/{id}/adjust", fixed: { decision: "DECLINE" }, tone: "danger", when: (r) => r.my_turn },
    ],
    links: [{ label: "Order", href: (r) => `/res/orders?open=${r.order_id}` }],
  },
  "res/allocations": {
    title: "Lot allocations", purpose: "Weighed lots matched to orders. Forward orders come first.", api: "/allocations", module: "orders", name: (r) => `${r.order_label} · ${r.quantity} kg`,
    cols: [{ key: "order_label", label: "Order" }, { key: "reservation_label", label: "Reservation", detail: true }, { key: "quantity", label: "Quantity", type: "kg", sort: true }, { key: "lot_label", label: "Lot" }, { key: "committed_at", label: "Assigned", type: "datetime", sort: true }, { key: "released_at", label: "Released", type: "datetime", detail: true }, { key: "state", label: "Status", type: "status" }],
    actions: [
      { key: "assign", label: "Assign lot", path: "/allocations/{id}/assign", when: (r) => r.is_seller && r.state === "UNASSIGNED", fields: [{ name: "lot_id", label: "Lot", type: "ref", ref: { path: "/lots", params: { state: "RELEASED" }, label: (r) => `${r.lot_code}, ${r.grade}, ${r.free} kg`, keep: (r) => Number(r.free) > 0 }, required: true }, { name: "quantity", label: "Quantity (kg)", type: "number", hint: "Leave empty to use as much as fits" }] },
      { key: "release", label: "Release lot", path: "/allocations/{id}/release", tone: "danger", when: (r) => r.is_seller && r.state === "ASSIGNED", fields: [REASON, { name: "replacement_lot_id", label: "Replacement lot", type: "ref", ref: { path: "/lots", params: { state: "RELEASED" }, label: (r) => `${r.lot_code}, ${r.grade}, ${r.free} kg` } }] },
    ],
    links: [{ label: "Order", href: (r) => `/res/orders?open=${r.order_id}` }],
  },
  ...TRADE,
};

/** Flattens nested API values so that columns and edit forms can address them by one key. */
export function flatten(r: Row): Row {
  return {
    ...r,
    ...(r.terms?.criteria ? { tolerance_pct: r.terms.tolerance_pct, location: r.terms.location, criteria: r.terms.criteria, inspection_method: r.terms.inspection_method, shortfall_remedy: r.terms.shortfall_remedy, cancellation: r.terms.cancellation } : {}),
    ...(r.evidence?.statement ? { statement: r.evidence.statement, evidence_ref: r.evidence.ref } : {}),
    farm_directions: r.farm_point ? `${r.farm_point.latitude}, ${r.farm_point.longitude}. ${r.farm_point.instructions ?? ""}` : undefined,
    max_quantity: r.limits?.max_quantity,
    fulfillment: r.terms?.fulfillment,
    notes: r.terms?.notes,
    latest_quantity: r.latest?.quantity,
    latest_price: r.latest?.price,
    latest_due: r.latest?.due_on,
    proposed_quantity: r.proposal?.quantity,
    proposed_window: r.proposal?.deliver_from ? `${r.proposal.deliver_from} – ${r.proposal.deliver_to ?? ""}` : undefined,
  };
}
