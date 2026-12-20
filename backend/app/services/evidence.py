"""Private files: who may read them, and how a photo is cleaned before it becomes public."""
import io

from PIL import Image, ImageOps
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.act import invalid
from app.core.deps import CurrentUser
from app.core.rbac import REVIEWER_ROLES
from app.models.auth import Attachment
from app.models.contract import Acceptance, Agreement
from app.models.finance import Payment
from app.models.fulfilment import Dispute, Finding, Inspection, Proof, Shipment
from app.models.trade import Order

# Evidence that belongs to a trade: file column, RBAC module, path from the record to its order.
TRADE_EVIDENCE = (
    (Payment.evidence_ref, "settlement", select(Order, Payment.actor_id).join(Payment, Payment.order_id == Order.id)),
    (Proof.proof_ref, "logistics", select(Order, Shipment.carrier_id).join(Shipment, Shipment.order_id == Order.id).join(Proof, Proof.shipment_id == Shipment.id)),
    (Inspection.evidence_ref, "grading", select(Order, Inspection.inspector_id).join(Inspection, Inspection.order_id == Order.id)),
    (Finding.photo_ref, "grading", select(Order, Inspection.inspector_id).join(Inspection, Inspection.order_id == Order.id).join(Finding, Finding.inspection_id == Inspection.id)),
    (Dispute.evidence["ref"].as_string(), "grading", select(Order, Dispute.owner_id).join(Dispute, Dispute.order_id == Order.id)),
    (Acceptance.evidence_ref, "agreements", select(Order, Acceptance.actor_id).join(Agreement, Agreement.order_id == Order.id).join(Acceptance, Acceptance.agreement_id == Agreement.id)),
    (Agreement.cancel_evidence_ref, "agreements", select(Order, Agreement.created_by).join(Agreement, Agreement.order_id == Order.id)),
)


async def may_read(db: AsyncSession, cu: CurrentUser, att: Attachment) -> bool:
    """The uploader and assigned reviewers; for trade evidence also the two parties, the person on duty and permitted staff (SEC-02).

    Identity evidence and complaint evidence are in no trade record, so they stay with the uploader and the reviewers (FR-007).
    """
    if att.created_by == cu.id or cu.role_code in REVIEWER_ROLES:
        return True
    for column, module, path in TRADE_EVIDENCE:
        if not cu.has_permission(module, "view"):
            continue
        for order, on_duty in (await db.execute(path.where(column == f"evidence:{att.id}"))).all():
            if cu.is_staff or on_duty == cu.id or (cu.org_id is not None and cu.org_id in (order.buyer_id, order.seller_id)):
                return True
    return False


def clean_photo(data: bytes, content_type: str) -> bytes:
    """SEC-14 / SEC-20: decodes the picture and writes it again without camera, location or other metadata."""
    kind = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}[content_type]
    try:
        with Image.open(io.BytesIO(data), formats=[kind]) as src:
            if src.width * src.height > 50_000_000:
                raise ValueError("too many pixels")
            img = ImageOps.exif_transpose(src)
            img.load()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise invalid("INVALID_FILE", "This picture cannot be read. Upload another one.", "មិនអាចអានរូបភាពនេះបានទេ។ សូមបញ្ចូលរូបផ្សេង។")
    clean = Image.new(img.mode, img.size)
    if img.mode == "P":
        clean.putpalette(img.getpalette() or [])
    clean.paste(img)
    out = io.BytesIO()
    clean.save(out, kind, **({} if kind == "PNG" else {"quality": 88}))
    return out.getvalue()

