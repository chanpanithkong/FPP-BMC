"""Role & permission catalogue — GENERATED from the SRS by srs-app-builder/scripts/gen_rbac.py.

Source:  Section 'Role and Permission Matrix'. Review, then edit freely.
Flags: V=view C=create U=update D=delete A=approve J=reject P=process(post/issue/start/deliver)
       R=reverse X=cancel/void E=export/print M=manage(module actions such as publish, accept or reserve; does NOT imply C or U, SRS 16.2)
"""
import re
from typing import Dict, List, Tuple

CORE_MODULES: List[str] = ["dashboard", "users", "roles", "settings", "notifications", "reports"]

# SRS module code -> permission key(s):
#   M01 Marketplace access -> users, roles
#   M02 Farms and cooperative mandates -> farms
#   M03 Crop seasons and field updates -> seasons
#   M04 Harvest forecasting and capacity -> forecasts
#   M05 Produce listings and discovery -> listings
#   M06 Buyer demand and market prices -> demand
#   M07 Offers and competitive bidding -> negotiations
#   M08 Advance reservations and orders -> orders
#   M09 Farm purchase agreements -> agreements
#   M10 Harvest lots and traceability -> lots
#   M11 Grading and quantity acceptance -> grading
#   M12 Collection and delivery -> logistics
#   M13 Deposits and final settlement -> settlement
#   M14 Reputation and case management -> reputation
#   M15 Harvest alerts and Telegram -> alerts
#   M16 Analytics and governance -> governance
BUSINESS_MODULES: List[str] = [
    "farms",
    "seasons",
    "forecasts",
    "listings",
    "demand",
    "negotiations",
    "orders",
    "agreements",
    "lots",
    "grading",
    "logistics",
    "settlement",
    "reputation",
    "alerts",
    "governance",
]

MODULES: List[str] = CORE_MODULES + [m for m in BUSINESS_MODULES if m not in CORE_MODULES]

# Role code -> (Name EN, Name KM, Description).  TODO: fill Khmer names if the SRS gives none.
ROLE_DEFINITIONS: Dict[str, Tuple[str, str, str]] = {
    "SUPER_ADMIN": ("Super Administrator", "អ្នកគ្រប់គ្រងជាន់ខ្ពស់", "Full system access"),
    "PLATFORM_ADMINISTRATOR": ("Platform administrator", "អ្នកគ្រប់គ្រងវេទិកា", "Assigned duties in marketplace access, analytics and governance, reputation and case management."),
    "FARMER": ("Farmer", "កសិករ", "Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, marketplace access, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, harvest alerts and telegram, analytics and governance."),
    "BUYER": ("Buyer", "អ្នកទិញ", "Assigned duties in buyer demand and market prices, offers and competitive bidding, advance reservations and orders, harvest alerts and telegram, farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance, collection and delivery, deposits and final settlement, reputation and case management, analytics and governance."),
    "QUALITY_INSPECTOR": ("Quality inspector", "អ្នកត្រួតពិនិត្យគុណភាព", "Assigned duties in grading and quantity acceptance, farm purchase agreements, advance reservations and orders, harvest lots and traceability, collection and delivery."),
    "DISPATCHER": ("Dispatcher", "អ្នកចាត់ចែងដឹកជញ្ជូន", "Assigned duties in collection and delivery, farms and cooperative mandates, advance reservations and orders, farm purchase agreements, harvest lots and traceability, grading and quantity acceptance."),
    "FINANCE_OFFICER": ("Finance officer", "មន្ត្រីហិរញ្ញវត្ថុ", "Assigned duties in deposits and final settlement, farm purchase agreements, advance reservations and orders, grading and quantity acceptance, collection and delivery, analytics and governance."),
    "MARKETPLACE_MODERATOR": ("Marketplace moderator", "អ្នកសម្របសម្រួលទីផ្សារ", "Assigned duties in reputation and case management, marketplace access, buyer demand and market prices, produce listings and discovery, grading and quantity acceptance, analytics and governance."),
    "MARKETPLACE_AUDITOR": ("Marketplace auditor", "សវនករទីផ្សារ", "Assigned duties in analytics and governance, deposits and final settlement, grading and quantity acceptance, farm purchase agreements."),
    "SERVICE_WORKER": ("Service worker", "គណនីសេវាកម្ម", "Assigned duties in harvest forecasting and capacity, buyer demand and market prices, offers and competitive bidding, advance reservations and orders, deposits and final settlement, harvest alerts and telegram, analytics and governance, reputation and case management."),
    "COOPERATIVE_AGENT": ("Cooperative agent", "ភ្នាក់ងារសហគមន៍កសិកម្ម", "Assigned duties in farms and cooperative mandates, crop seasons and field updates, harvest forecasting and capacity, produce listings and discovery, advance reservations and orders, offers and competitive bidding, farm purchase agreements, harvest lots and traceability, harvest alerts and telegram, analytics and governance."),
    "DELIVERY_DRIVER": ("Delivery driver", "អ្នកបើកបរដឹកជញ្ជូន", "Assigned duties in collection and delivery, harvest lots and traceability."),
}

DEFAULT_RBAC_MATRIX: Dict[str, Dict[str, str]] = {
    "PLATFORM_ADMINISTRATOR": {
        "users": "V,C,U,M",
        "roles": "V,C,U,M",
        "reputation": "V",
        "governance": "V",
    },
    "FARMER": {
        "users": "V",
        "roles": "V",
        "farms": "V,C,U,M",
        "seasons": "V,C,U,M",
        "forecasts": "V,C,U,M",
        "listings": "V,C,U,M",
        "demand": "V,M",
        "negotiations": "V,M",
        "orders": "V,M",
        "agreements": "V,C,U,M",
        "lots": "V,C,U,M",
        "grading": "V",
        "logistics": "V,M",
        "settlement": "V,M",
        "reputation": "V,C,M",
        "alerts": "V,C,M",
        "governance": "V",
    },
    "BUYER": {
        "farms": "V",
        "seasons": "V",
        "forecasts": "V,M",
        "listings": "V,C,M",
        "demand": "V,C,U,M",
        "negotiations": "V,C,U,M",
        "orders": "V,C,U,M",
        "agreements": "V,C,M",
        "lots": "V",
        "grading": "V,C,M",
        "logistics": "V,M",
        "settlement": "V,M",
        "reputation": "V,C,M",
        "alerts": "V,C,U,M",
        "governance": "V",
    },
    "QUALITY_INSPECTOR": {
        "orders": "V",
        "agreements": "V",
        "lots": "V,M",
        "grading": "V,C,U,M",
        "logistics": "V",
    },
    "DISPATCHER": {
        "farms": "V",
        "orders": "V",
        "agreements": "V",
        "lots": "V,M",
        "grading": "V",
        "logistics": "V,C,U,M",
    },
    "FINANCE_OFFICER": {
        "orders": "V",
        "agreements": "V",
        "grading": "V",
        "logistics": "V",
        "settlement": "V,C,U,M",
        "governance": "V,M",
    },
    "MARKETPLACE_MODERATOR": {
        "users": "V,M",
        "roles": "V,M",
        "listings": "V,M",
        "demand": "V,M",
        "grading": "V,M",
        "reputation": "V,C,U,M",
        "governance": "V",
    },
    "MARKETPLACE_AUDITOR": {
        "agreements": "V",
        "grading": "V",
        "settlement": "V",
        "governance": "V,C,U,M",
    },
    "SERVICE_WORKER": {
        "forecasts": "V,M",
        "demand": "V,M",
        "negotiations": "V,M",
        "orders": "V,M",
        "settlement": "V,M",
        "reputation": "V,M",
        "alerts": "V,M",
        "governance": "V,M",
    },
    "COOPERATIVE_AGENT": {
        "farms": "V,C,M",
        "seasons": "V,C,M",
        "forecasts": "V,C,M",
        "listings": "V,C,M",
        "negotiations": "V,M",
        "orders": "V,M",
        "agreements": "V,C,M",
        "lots": "V,C,M",
        "alerts": "V,C,M",
        "governance": "V",
    },
    "DELIVERY_DRIVER": {
        "lots": "V",
        "logistics": "V,M",
    },
}


# Platform screens that the SRS matrix does not list (dashboard, inbox, settings).
for _role, _grants in DEFAULT_RBAC_MATRIX.items():
    _grants.setdefault("dashboard", "V")
    _grants.setdefault("notifications", "V")
DEFAULT_RBAC_MATRIX["PLATFORM_ADMINISTRATOR"]["settings"] = "V,U"

# Duties that a membership may grant inside one organization (FR-005). Platform roles are never delegated.
MEMBERSHIP_ROLES: List[str] = [
    "FARMER", "BUYER", "COOPERATIVE_AGENT", "QUALITY_INSPECTOR", "DISPATCHER", "FINANCE_OFFICER", "DELIVERY_DRIVER",
]
# Assigned reviewers for identity evidence and market samples (SRS 16.4).
REVIEWER_ROLES = ("SUPER_ADMIN", "MARKETPLACE_MODERATOR")
# Roles that read across organizations inside the modules they are granted.
STAFF_ROLES = (
    "SUPER_ADMIN", "PLATFORM_ADMINISTRATOR", "MARKETPLACE_MODERATOR", "MARKETPLACE_AUDITOR",
    "FINANCE_OFFICER", "DISPATCHER", "QUALITY_INSPECTOR", "SERVICE_WORKER",
)


def parse_flags(flag_str: str) -> dict[str, bool]:
    """Accepts "V,C,U" or compact SRS form "VCUDAJPXE"; dashes/blank mean no access."""
    flags = set(re.sub(r"[^VCUDAJPRXEM]", "", (flag_str or "").upper()))
    return {
        "can_view": "V" in flags,
        "can_create": "C" in flags,
        "can_update": "U" in flags,
        "can_delete": "D" in flags,
        "can_approve": "A" in flags,
        "can_reject": "J" in flags,
        "can_process": "P" in flags,
        "can_reverse": "R" in flags,
        "can_cancel": "X" in flags,
        "can_export": "E" in flags,
        "can_manage": "M" in flags,
    }
