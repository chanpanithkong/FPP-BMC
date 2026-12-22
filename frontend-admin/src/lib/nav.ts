// Navigation config — the ONLY file to edit when adding modules to the sidebar.
// Groups follow the SRS screen inventory. Labels are English source strings; Khmer comes from
// lib/locales/km.json via tr(). `module` must match a key in backend app/core/rbac.py MODULES.
import type { LucideIcon } from "lucide-react";
import {
  Award, Banknote, Bell, BellRing, BookmarkCheck, CalendarCheck, CalendarDays, CalendarRange, Boxes, CircleAlert, ClipboardList, Eye, FileSignature, Gavel, Grid2x2, Handshake, Image, Landmark, Layers,
  LayoutDashboard, ListChecks, MapPin, Package, PackageCheck, ReceiptText, ScrollText, Search, SearchCheck, Settings, ShieldCheck, ShoppingBasket, Sprout, Store, Tag, Target, Tractor, TrendingUp, UserCheck, Users, Wheat,
  ArrowLeftRight, Camera, ChartColumn, ClipboardCheck, Download, FilePen, Flag, History, Link2, MessageSquare, QrCode, Route, Scale, Send, Split, Star, Truck, Undo2, Webhook, Weight,
} from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
  module: string;
  /** Permission needed to see the item; "view" when omitted */
  action?: string;
}

export interface NavGroup {
  key: string;
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    key: "main",
    label: "Main",
    items: [
      { href: "/", label: "Dashboard", icon: LayoutDashboard, module: "dashboard" },
      { href: "/mkt/workspace", label: "Find produce", icon: Search, module: "listings" },
      { href: "/hvt/workspace", label: "Harvest calendar", icon: CalendarDays, module: "forecasts" },
      { href: "/res/workspace", label: "Commitment review", icon: ClipboardList, module: "orders" },
      { href: "/agr/workspace", label: "Agreement history", icon: History, module: "agreements" },
      { href: "/lot/workspace", label: "Trace a lot", icon: Route, module: "lots" },
      { href: "/pay/workspace", label: "Trade reconciliation", icon: Scale, module: "settlement" },
    ],
  },
  {
    key: "farm",
    label: "Farms",
    items: [
      { href: "/far/farms", label: "Farms", icon: Tractor, module: "farms" },
      { href: "/far/plots", label: "Plots", icon: Grid2x2, module: "farms" },
      { href: "/far/locations", label: "Pickup locations", icon: MapPin, module: "farms" },
      { href: "/far/mandates", label: "Cooperative mandates", icon: FileSignature, module: "farms" },
      { href: "/far/certifications", label: "Certificates", icon: Award, module: "listings" },
    ],
  },
  {
    key: "season",
    label: "Crop seasons",
    items: [
      { href: "/crp/crops", label: "Crops", icon: Wheat, module: "seasons" },
      { href: "/crp/seasons", label: "Seasons", icon: Sprout, module: "seasons" },
      { href: "/crp/observations", label: "Field updates", icon: Eye, module: "seasons" },
      { href: "/crp/milestones", label: "Milestones", icon: CalendarCheck, module: "seasons" },
    ],
  },
  {
    key: "harvest",
    label: "Harvest",
    items: [
      { href: "/hvt/forecasts", label: "Harvest forecasts", icon: CalendarRange, module: "forecasts" },
      { href: "/hvt/readiness", label: "Harvest readiness", icon: BellRing, module: "forecasts" },
      { href: "/hvt/supply-pools", label: "Supply pools", icon: Layers, module: "forecasts" },
      { href: "/hvt/shortfalls", label: "Shortfalls", icon: CircleAlert, module: "forecasts" },
    ],
  },
  {
    key: "market",
    label: "Marketplace",
    items: [
      { href: "/mkt/listings", label: "Listings", icon: Store, module: "listings" },
      { href: "/mkt/listing-media", label: "Listing photos", icon: Image, module: "listings" },
      { href: "/mkt/watchlists", label: "Watchlists", icon: BookmarkCheck, module: "listings" },
      { href: "/mkt/searches", label: "Saved searches", icon: SearchCheck, module: "listings" },
      { href: "/src/requests", label: "Buyer requests", icon: ShoppingBasket, module: "demand" },
      { href: "/src/matches", label: "Matches", icon: Target, module: "demand" },
      { href: "/src/price-samples", label: "Price samples", icon: Tag, module: "demand" },
      { href: "/src/price-bulletins", label: "Price bulletins", icon: TrendingUp, module: "demand" },
    ],
  },
  {
    key: "trade",
    label: "Trading",
    items: [
      { href: "/neg/offers", label: "Offers", icon: Handshake, module: "negotiations" },
      { href: "/neg/counters", label: "Counteroffers", icon: ScrollText, module: "negotiations" },
      { href: "/neg/auctions", label: "Auctions", icon: Gavel, module: "negotiations" },
      { href: "/neg/bids", label: "Bids", icon: Banknote, module: "negotiations" },
      { href: "/res/reservations", label: "Reservations", icon: Package, module: "orders" },
      { href: "/res/orders", label: "Orders", icon: ReceiptText, module: "orders" },
      { href: "/res/order-lines", label: "Order lines", icon: ListChecks, module: "orders" },
      { href: "/res/allocations", label: "Lot allocations", icon: PackageCheck, module: "orders" },
    ],
  },
  {
    key: "agreement",
    label: "Agreements",
    items: [
      { href: "/agr/agreements", label: "Agreements", icon: FileSignature, module: "agreements" },
      { href: "/agr/acceptances", label: "Acceptances", icon: ShieldCheck, module: "agreements" },
      { href: "/agr/amendments", label: "Amendments", icon: FilePen, module: "agreements" },
      { href: "/agr/schedules", label: "Installments", icon: CalendarDays, module: "agreements" },
    ],
  },
  {
    key: "lots",
    label: "Lots and weights",
    items: [
      { href: "/lot/lots", label: "Harvest lots", icon: Boxes, module: "lots" },
      { href: "/lot/weighings", label: "Weighings", icon: Weight, module: "lots" },
      { href: "/lot/movements", label: "Movements", icon: ArrowLeftRight, module: "lots" },
      { href: "/lot/lot-links", label: "Lot splits", icon: Split, module: "lots" },
    ],
  },
  {
    key: "delivery",
    label: "Delivery",
    items: [
      { href: "/log/shipments", label: "Shipments", icon: Truck, module: "logistics" },
      { href: "/log/cargo", label: "Cargo", icon: Package, module: "logistics" },
      { href: "/log/handoffs", label: "Handoffs", icon: Handshake, module: "logistics" },
      { href: "/log/proofs", label: "Delivery proofs", icon: Camera, module: "logistics" },
    ],
  },
  {
    key: "quality",
    label: "Quality",
    items: [
      { href: "/qlt/inspections", label: "Inspections", icon: ClipboardCheck, module: "grading" },
      { href: "/qlt/findings", label: "Findings", icon: ListChecks, module: "grading" },
      { href: "/qlt/decisions", label: "Acceptance decisions", icon: PackageCheck, module: "grading" },
      { href: "/qlt/disputes", label: "Disputes", icon: CircleAlert, module: "grading" },
    ],
  },
  {
    key: "money",
    label: "Payments",
    items: [
      { href: "/pay/intents", label: "Payment requests", icon: QrCode, module: "settlement" },
      { href: "/pay/payments", label: "Payments", icon: Banknote, module: "settlement" },
      { href: "/pay/invoices", label: "Invoices", icon: ReceiptText, module: "settlement" },
      { href: "/pay/refunds", label: "Refunds", icon: Undo2, module: "settlement" },
    ],
  },
  {
    key: "trust",
    label: "Trust",
    items: [
      { href: "/rat/reviews", label: "Reviews", icon: MessageSquare, module: "reputation" },
      { href: "/rat/scores", label: "Ratings", icon: Star, module: "reputation" },
      { href: "/rat/complaints", label: "Complaints", icon: Flag, module: "reputation" },
      { href: "/rat/appeals", label: "Appeals", icon: Gavel, module: "reputation" },
    ],
  },
  {
    key: "alerts",
    label: "Alerts",
    items: [
      { href: "/alt/notifications", label: "Harvest alerts", icon: BellRing, module: "alerts" },
      { href: "/alt/subscriptions", label: "Alert channels", icon: Send, module: "alerts" },
      { href: "/alt/deliveries", label: "Chat deliveries", icon: Bell, module: "alerts" },
      { href: "/alt/chat-links", label: "Chat links", icon: Link2, module: "alerts" },
    ],
  },
  {
    key: "governance",
    label: "Reports and audit",
    items: [
      { href: "/reports", label: "Report explorer", icon: ChartColumn, module: "governance" },
      { href: "/gov/reports", label: "Saved reports", icon: ScrollText, module: "governance" },
      { href: "/gov/exports", label: "Exports", icon: Download, module: "governance" },
      { href: "/gov/audits", label: "Audit trail", icon: ScrollText, module: "governance" },
      { href: "/gov/reconciliations", label: "Nightly differences", icon: Scale, module: "governance" },
      { href: "/gov/events", label: "Partner events", icon: Webhook, module: "governance" },
    ],
  },
  {
    key: "access",
    label: "Marketplace access",
    items: [
      { href: "/iam/users", label: "Marketplace users", icon: UserCheck, module: "users" },
      { href: "/iam/organizations", label: "Organizations", icon: Landmark, module: "users" },
      { href: "/iam/memberships", label: "Memberships", icon: Users, module: "users" },
      { href: "/iam/verifications", label: "Verifications", icon: ShieldCheck, module: "users" },
    ],
  },
  // __MODULE_NAV_GROUPS__  (insert one group per SRS navigation group here)
  {
    key: "admin",
    label: "Administration",
    items: [
      { href: "/users", label: "Users & Roles", icon: Users, module: "users", action: "create" },
      { href: "/audit-logs", label: "Audit Log", icon: ScrollText, module: "settings" },
      { href: "/notifications", label: "Notifications", icon: Bell, module: "notifications" },
      { href: "/settings", label: "Settings", icon: Settings, module: "settings" },
    ],
  },
];

// Quick-create menu in the top bar. Pages open their create form when `?create=1` is present.
// `seller`: only useful while acting for an organization that can sell.
export const QUICK_ACTIONS: { href: string; label: string; module: string; action?: string; seller?: boolean }[] = [
  { href: "/src/requests?create=1", label: "New request", module: "demand" },
  { href: "/neg/offers?create=1", label: "New offer", module: "negotiations" },
  { href: "/mkt/watchlists?create=1", label: "New watchlist", module: "listings" },
  { href: "/src/price-samples?create=1", label: "Add price sample", module: "demand" },
  { href: "/crp/observations?create=1", label: "Record update", module: "seasons", action: "manage", seller: true },
  { href: "/hvt/forecasts?create=1", label: "New forecast", module: "forecasts", seller: true },
  { href: "/hvt/readiness?create=1", label: "Announce readiness", module: "forecasts", seller: true },
  { href: "/mkt/listings?create=1", label: "New listing", module: "listings", seller: true },
  { href: "/lot/lots?create=1", label: "Register lot", module: "lots", action: "manage", seller: true },
  { href: "/qlt/inspections?create=1", label: "Open inspection", module: "grading", action: "update" },
  { href: "/log/shipments?create=1", label: "Plan shipment", module: "logistics" },
  { href: "/pay/invoices?create=1", label: "New invoice", module: "settlement" },
  { href: "/rat/complaints?create=1", label: "Report a problem", module: "reputation" },
  { href: "/gov/reports?create=1", label: "Run report", module: "governance", action: "manage" },
  { href: "/iam/users?create=1", label: "Register user", module: "users" },
  { href: "/iam/organizations?create=1", label: "New organization", module: "users" },
];

// Global search (Ctrl+K): a query starting with a document prefix jumps to that list page.
export const SEARCH_PREFIX_ROUTES: { prefix: string; href: string }[] = [
  { prefix: "KF-", href: "/res/orders" },
  { prefix: "RSV-", href: "/res/reservations" },
  { prefix: "LST-", href: "/mkt/listings" },
  { prefix: "OFR-", href: "/neg/offers" },
  { prefix: "AUC-", href: "/neg/auctions" },
  { prefix: "REQ-", href: "/src/requests" },
  { prefix: "SEA-", href: "/crp/seasons" },
  { prefix: "FCT-", href: "/hvt/forecasts" },
  { prefix: "SP-", href: "/hvt/supply-pools" },
  { prefix: "LOT-", href: "/lot/lots" },
  { prefix: "AGR-", href: "/agr/agreements" },
  { prefix: "AMD-", href: "/agr/amendments" },
  { prefix: "SHP-", href: "/log/shipments" },
  { prefix: "INS-", href: "/qlt/inspections" },
  { prefix: "PAY-", href: "/pay/intents" },
  { prefix: "INV-", href: "/pay/invoices" },
  { prefix: "CMP-", href: "/rat/complaints" },
  { prefix: "CER-", href: "/far/certifications" },
  { prefix: "VER-", href: "/iam/verifications" },
];
// Fallback list page for free-text searches.
export const SEARCH_FALLBACK_ROUTE = "/mkt/listings";
