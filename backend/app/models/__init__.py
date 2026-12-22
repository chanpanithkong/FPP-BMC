"""Import every model module here so Base.metadata sees all tables (used by create_all and Alembic)."""
from sqlalchemy import Index

from app.models.auth import (
    Attachment,
    AuditLog,
    BackgroundJobRun,
    Branch,
    DocumentSequence,
    LoginHistory,
    Notification,
    RefreshToken,
    Role,
    RolePermission,
    SystemSetting,
    TaxCode,
    Tenant,
    User,
)

from app.models.access import (  # noqa: E402
    Organization,
    Membership,
    Verification,
    IdempotencyRecord,
    AlertTask,
)
from app.models.farming import (  # noqa: E402
    Farm,
    Plot,
    Location,
    LocationShare,
    Mandate,
    Crop,
    Season,
    Observation,
    Milestone,
)
from app.models.harvest import (  # noqa: E402
    Forecast,
    SupplyPool,
    Shortfall,
    Readiness,
    Lot,
)
from app.models.market import (  # noqa: E402
    Listing,
    ListingMedia,
    Search,
    Watchlist,
    BuyerRequest,
    Match,
    PriceSample,
    PriceBulletin,
)
from app.models.trade import (  # noqa: E402
    Offer,
    Counter,
    Auction,
    Bid,
    Reservation,
    Order,
    OrderLine,
    Allocation,
)
from app.models.contract import (  # noqa: E402
    Agreement,
    Acceptance,
    Amendment,
    Schedule,
    Weighing,
    Movement,
    LotLink,
)
from app.models.fulfilment import (  # noqa: E402
    Inspection,
    Finding,
    Decision,
    Dispute,
    Shipment,
    Cargo,
    Handoff,
    Proof,
)
from app.models.finance import (  # noqa: E402
    Intent,
    Payment,
    Invoice,
    Refund,
)
from app.models.oversight import (  # noqa: E402
    Review,
    Score,
    Complaint,
    Appeal,
    Subscription,
    Delivery,
    ChatLink,
    Report,
    PartnerEvent,
    Export,
)

# Tables that grow with the market and are listed newest first
NEWEST_FIRST = tuple(m.__table__ for m in (Farm, Plot, Season, Observation, Forecast, SupplyPool, Lot, Listing, Reservation, Order, Offer, Movement, Shipment, Payment, Invoice))
for _t in NEWEST_FIRST:
    if f"ix_{_t.name}_created_at" not in {i.name for i in _t.indexes}:
        Index(f"ix_{_t.name}_created_at", _t.c.created_at)

from app.models import search_copy  # noqa: E402,F401  (keeps the search copy on listings up to date)
from app.models import row_security  # noqa: E402,F401  (database policies for the requests of traders)

# __MODULE_MODEL_IMPORTS__  (add: from app.models.<module> import ...)

__all__ = [
    "Attachment",
    "AuditLog",
    "BackgroundJobRun",
    "Branch",
    "DocumentSequence",
    "LoginHistory",
    "Notification",
    "RefreshToken",
    "Role",
    "RolePermission",
    "SystemSetting",
    "TaxCode",
    "Tenant",
    "User",
    "Organization",
    "Membership",
    "Verification",
    "IdempotencyRecord",
    "AlertTask",
    "Farm",
    "Plot",
    "Location",
    "LocationShare",
    "Mandate",
    "Crop",
    "Season",
    "Observation",
    "Milestone",
    "Forecast",
    "SupplyPool",
    "Shortfall",
    "Readiness",
    "Lot",
    "Listing",
    "ListingMedia",
    "Search",
    "Watchlist",
    "BuyerRequest",
    "Match",
    "PriceSample",
    "PriceBulletin",
    "Offer",
    "Counter",
    "Auction",
    "Bid",
    "Reservation",
    "Order",
    "OrderLine",
    "Allocation",
    "Agreement",
    "Acceptance",
    "Amendment",
    "Schedule",
    "Weighing",
    "Movement",
    "LotLink",
    "Inspection",
    "Finding",
    "Decision",
    "Dispute",
    "Shipment",
    "Cargo",
    "Handoff",
    "Proof",
    "Intent",
    "Payment",
    "Invoice",
    "Refund",
    "Review",
    "Score",
    "Complaint",
    "Appeal",
    "Subscription",
    "Delivery",
    "ChatLink",
    "Report",
    "PartnerEvent",
    "Export",
]
