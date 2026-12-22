// Types and shared pieces of the screen configuration in resources.ts and resources-trade.ts.
import { humanize, localDay } from "@/lib/format";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Row = Record<string, any>;

export interface Ctx {
  userId: string;
  roleCode: string;
  orgId: string;
  orgKind: string;
  canSell: boolean;
  /** The caller works for the marketplace, not for a trading organization */
  staff: boolean;
  /** Super administrator or moderator */
  reviewer: boolean;
}

export type ColType = "text" | "kg" | "money" | "number" | "percent" | "date" | "datetime" | "status" | "code" | "bool" | "tags" | "evidence" | "grades" | "lines" | "reasons" | "filters" | "photo" | "terms" | "criteria" | "changes" | "report" | "text-list" | "label" | "json" | "quoted" | "badges";

export interface Col {
  key: string;
  label: string;
  type?: ColType;
  sort?: boolean;
  /** Only in the record view, not in the table */
  detail?: boolean;
}

export interface Ref {
  path: string;
  label: (r: Row) => string;
  /** Column that holds the chosen value; "id" when omitted */
  value?: string;
  params?: Record<string, string>;
  keep?: (r: Row, ctx: Ctx) => boolean;
  /** Choices are kept on the device for use without a connection */
  offline?: boolean;
}

export interface Field {
  name: string;
  label: string;
  type?: "text" | "textarea" | "number" | "date" | "datetime" | "select" | "ref" | "refs" | "bool" | "tags" | "evidence" | "file" | "grades" | "criteria" | "pin";
  required?: boolean;
  options?: { value: string; label: string }[];
  ref?: Ref;
  default?: string | boolean | string[] | (() => string);
  hint?: string;
  /** Nested body path, for example "terms.notes". Defaults to `name`. */
  to?: string;
  show?: (v: Row) => boolean;
  /** An edit form starts with the default, not with the stored row (a choice that is not stored) */
  fresh?: boolean;
}

export interface Action {
  key: string;
  label: string;
  module?: string;
  perm?: string;
  when?: (r: Row, ctx: Ctx) => boolean;
  path: string | ((r: Row) => string);
  method?: "POST" | "PATCH";
  fields?: Field[];
  /** Fields start with the row's values and row_version is sent (PATCH). */
  edit?: boolean;
  fixed?: Row | ((r: Row) => Row);
  tone?: "primary" | "outline" | "danger";
  note?: string;
  /** Where to go after success, given the server's answer */
  then?: (res: Row, r: Row) => string;
  /** Shows a value that the server returns only once */
  reveal?: (res: Row) => string;
}

export interface RowLink {
  label: string;
  href: (r: Row) => string;
  when?: (r: Row, ctx: Ctx) => boolean;
  module?: string;
  perm?: string;
  download?: string;
}

export interface Create {
  label: string;
  path?: string;
  perm?: string;
  fields: Field[];
  form?: boolean;
  when?: (ctx: Ctx) => boolean;
  /** Without a connection the entry is saved on the device and sent later */
  offline?: boolean;
}

export interface Resource {
  title: string;
  purpose: string;
  api: string;
  module: string;
  search?: boolean;
  noHistory?: boolean;
  name: (r: Row) => string;
  cols: Col[];
  filters?: Field[];
  create?: Create;
  actions?: Action[];
  links?: RowLink[];
}

// ---------------------------------------------------------------- helpers
export const opts = (...codes: string[]) => codes.map((c) => ({ value: c, label: humanize(c) }));
export const CURRENCY: Field = { name: "currency", label: "Currency", type: "select", options: [{ value: "USD", label: "USD" }, { value: "KHR", label: "KHR" }], default: "USD", required: true };
/** LOC-05: stored values are in kg, so an edit form starts in kg too. */
export const UNIT: Field = { name: "unit", label: "Unit for quantities and prices", type: "select", options: [{ value: "kg", label: "Kilogram (kg)" }, { value: "t", label: "Tonne (1,000 kg)" }], default: "kg", required: true, fresh: true, hint: "Weigh sacks and crates first, then enter the weight" };
export const AS_ENTERED: Col = { key: "quoted", label: "As entered", type: "quoted", detail: true };
export const NOTE: Field = { name: "note", label: "Note", type: "textarea" };
export const REASON: Field = { name: "reason", label: "Reason", type: "textarea", required: true };
export const status = (...codes: string[]): Field => ({ name: "status", label: "Status", type: "select", options: opts(...codes) });

export const PROVINCES = [
  "Banteay Meanchey", "Battambang", "Kampong Cham", "Kampong Chhnang", "Kampong Speu", "Kampong Thom", "Kampot", "Kandal", "Kep", "Koh Kong", "Kratie",
  "Mondulkiri", "Oddar Meanchey", "Pailin", "Phnom Penh", "Preah Sihanouk", "Preah Vihear", "Prey Veng", "Pursat", "Ratanakiri", "Siem Reap", "Stung Treng",
  "Svay Rieng", "Takeo", "Tboung Khmum",
];
export const province = (name: string, label: string, required = true): Field => ({ name, label, type: "select", options: PROVINCES.map((p) => ({ value: p, label: p })), required });

export const CROPS: Ref = { path: "/crops", label: (r) => `${r.name_en} ${r.variety}`, keep: (r) => r.state === "PUBLISHED" };
export const ORGS: Ref = { path: "/organizations", label: (r) => r.name_en };
export const USERS: Ref = { path: "/users", label: (r) => `${r.full_name_en} (${r.role_code ? humanize(r.role_code) : ""})` };
export const MY_FARMS: Ref = { path: "/farms", label: (r) => `${r.display_name}, ${r.commune}`, keep: (r, c) => !!r.organization_id && (r.organization_id === c.orgId || c.canSell) };
export const MY_SEASONS: Ref = { path: "/seasons", offline: true, label: (r) => `${r.doc_no}, ${r.crop_label ?? ""}, ${r.farm_label ?? ""}`, keep: (r) => !!r.plot_id && r.status !== "CLOSED" };
export const MY_FORECASTS: Ref = { path: "/forecasts", params: { status: "PUBLISHED" }, label: (r) => `${r.doc_no}, ${r.crop_label ?? ""}`, keep: (r) => "reserve_rate" in r };
export const MY_POOLS: Ref = { path: "/supply-pools", label: (r) => `${r.code}, ${r.season_label ?? ""} (${r.available} kg)`, keep: (r) => "cap" in r };
export const OPEN_LISTINGS: Ref = { path: "/listings", params: { status: "PUBLISHED" }, label: (r) => `${r.headline}, ${r.rate} ${r.currency}/kg`, keep: (r, c) => r.seller_id !== c.orgId };
export const MY_LISTINGS: Ref = { path: "/listings", label: (r) => `${r.doc_no}, ${r.headline}`, keep: (r) => r.is_mine };
export const MY_REQUESTS: Ref = { path: "/requests", params: { status: "PUBLISHED" }, label: (r) => `${r.doc_no}, ${r.crop_label ?? ""}, ${r.quantity} kg`, keep: (r, c) => r.buyer_id === c.orgId };
export const MY_ORDERS: Ref = { path: "/orders", label: (r) => `${r.doc_no}, ${r.quantity} kg`, keep: (r) => !!r.my_side };

export const own = (r: Row, c: Ctx) => c.roleCode === "SUPER_ADMIN" || r.created_by === c.userId;
