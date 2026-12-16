"""
Web Push (VAPID) notification service and scheduled reminder helpers for SWAPSPACE.

Web Push delivers background alerts to browsers and the installed Android app
using encrypted HTTP calls authenticated with VAPID (Voluntary Application
Server Identification) keys. All push network calls run strictly after DB commit
so temporary push-service errors never block normal app actions.
"""

from functools import lru_cache
import json
from datetime import datetime, timezone

from flask import current_app, has_app_context
from py_vapid import Vapid
from pywebpush import WebPushException, webpush
from sqlalchemy import event
from sqlalchemy.orm import Session, object_session, selectinload

from extensions import db
from models import AdminAction, BorrowRequest, Item, Notification, PushSubscription, User
from utils import get_ist_timezone

_HOOKS_REGISTERED = False


def is_push_configured(app_config=None):
    """Return True when both VAPID keys are available for sending Web Push."""
    cfg = app_config
    if cfg is None:
        if not has_app_context():
            return False
        cfg = current_app.config
    return bool((cfg.get("VAPID_PUBLIC_KEY") or "").strip() and (cfg.get("VAPID_PRIVATE_KEY") or "").strip())


def sanitize_internal_link(link_url, fallback="/borrow/notifications"):
    """Accept only local relative paths starting with '/' to prevent open redirects."""
    raw = (link_url or "").strip()
    if raw.startswith("/") and not raw.startswith("//") and len(raw) <= 255:
        return raw
    return fallback


def infer_notification_title(message, link_url=None):
    """Map notification text cleanly to a concise Android / desktop banner title."""
    text = (message or "").lower()
    path = (link_url or "").lower()

    if "test notification" in text:
        return "Test alert"
    if "due back today" in text or "ends today" in text:
        return "Return due today"
    if "overdue" in text:
        return "Overdue return reminder"
    if "requested '" in text:
        return "New borrow request"
    if "was approved" in text:
        return "Borrow request approved"
    if "was rejected" in text:
        return "Borrow request declined"
    if "marked as handed over" in text:
        return "Item handed over"
    if "marked as returned" in text:
        return "Item returned"
    if "cancelled their request" in text:
        return "Borrow request cancelled"
    if "-star review" in text:
        return "New review received"
    if text.startswith("support reply"):
        return "Support response"
    if text.startswith("new support ") or path.startswith("/admin/support"):
        return "New support ticket"
    if "removed your listing" in text:
        return "Listing removed"
    if "restored your listing" in text:
        return "Listing restored"
    return "SWAPSPACE alert"


def attach_push_title(notification, title):
    """Attach an explicit push banner title to an uncommitted Notification instance."""
    clean_title = (title or "").strip()[:80]
    if clean_title:
        setattr(notification, "_custom_push_title", clean_title)


def build_push_payload(title, body, link_url=None, notif_id=None):
    """Build the JSON string consumed by static/sw.js on push delivery."""
    safe_url = sanitize_internal_link(link_url)
    tag_suffix = str(notif_id) if notif_id is not None else "general"
    return json.dumps(
        {
            "title": (title or "SWAPSPACE")[:80],
            "body": (body or "Open SWAPSPACE to read your update.")[:300],
            "url": safe_url,
            "tag": f"swapspace-alert-{tag_suffix}",
            "icon": "/static/icons/icon-192.png",
            "badge": "/static/icons/logo-light.png",
        }
    )


@lru_cache(maxsize=4)
def _parse_vapid_key(raw_private_key):
    """Parse and cache a VAPID private key object cleanly without exposing secrets."""
    cleaned = (raw_private_key or "").strip()
    if not cleaned:
        return None
    if "BEGIN " in cleaned:
        return Vapid.from_pem(cleaned.encode("utf-8"))
    return Vapid.from_string(cleaned)


def send_web_push(subscription_info, payload_json, vapid_private_key, vapid_subject):
    """
    Send one encrypted Web Push notification.
    Returns (ok, is_stale_endpoint) where HTTP 404/410 signals the device token
    is no longer valid and should be deleted.
    """
    try:
        vapid_key = _parse_vapid_key(vapid_private_key)
        if vapid_key is None:
            return False, False
        webpush(
            subscription_info=subscription_info,
            data=payload_json,
            vapid_private_key=vapid_key,
            vapid_claims={"sub": vapid_subject or "mailto:swapspaceadmin@gmail.com"},
            ttl=86400,
            timeout=8,
        )
        return True, False
    except WebPushException as exc:
        status_code = exc.response.status_code if exc.response is not None else None
        is_stale = status_code in (404, 410)
        return False, is_stale
    except Exception:
        return False, False


def dispatch_push_notifications(bind, pending_items, vapid_private_key, vapid_subject):
    """
    Look up saved PushSubscription endpoints for pending notifications, send Web Push
    to each active device, and delete expired endpoints (HTTP 404 / 410).
    """
    stats = {"sent": 0, "failed": 0, "removed_stale": 0}
    if not pending_items or not vapid_private_key or bind is None:
        return stats

    user_ids = sorted({item["user_id"] for item in pending_items if item.get("user_id")})
    if not user_ids:
        return stats

    with Session(bind=bind) as session:
        subs = (
            session.execute(
                db.select(PushSubscription).where(PushSubscription.user_id.in_(user_ids))
            )
            .scalars()
            .all()
        )
        if not subs:
            return stats

        subs_by_user = {}
        for sub in subs:
            subs_by_user.setdefault(sub.user_id, []).append(sub)

        stale_ids = set()
        for item in pending_items:
            user_subs = subs_by_user.get(item["user_id"], ())
            if not user_subs:
                continue
            payload_json = build_push_payload(
                title=item.get("title") or "SWAPSPACE alert",
                body=item.get("body") or "",
                link_url=item.get("url"),
                notif_id=item.get("notif_id"),
            )
            for sub in user_subs:
                if sub.id in stale_ids:
                    continue
                sub_info = {
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                }
                ok, is_stale = send_web_push(
                    sub_info, payload_json, vapid_private_key, vapid_subject
                )
                if ok:
                    stats["sent"] += 1
                else:
                    stats["failed"] += 1
                    if is_stale:
                        stale_ids.add(sub.id)

        if stale_ids:
            stale_rows = (
                session.execute(
                    db.select(PushSubscription).where(PushSubscription.id.in_(stale_ids))
                )
                .scalars()
                .all()
            )
            for stale_row in stale_rows:
                session.delete(stale_row)
            session.commit()
            stats["removed_stale"] = len(stale_rows)

    return stats


def register_push_hooks():
    """
    Attach SQLAlchemy listeners once so committed Notification rows trigger Web Push
    automatically while rolled-back transactions never send push alerts.
    """
    global _HOOKS_REGISTERED
    if _HOOKS_REGISTERED:
        return
    _HOOKS_REGISTERED = True

    @event.listens_for(Notification, "after_insert")
    def _queue_notification_for_push(_mapper, _connection, target):
        if not has_app_context() or not is_push_configured():
            return
        if current_app.config.get("DISABLE_PUSH_HOOKS"):
            return
        sess = object_session(target)
        if sess is None:
            return
        custom_title = getattr(target, "_custom_push_title", None)
        title = custom_title or infer_notification_title(target.message, target.link_url)
        sess.info.setdefault("_pending_push_notifications", []).append(
            {
                "notif_id": target.id,
                "user_id": target.user_id,
                "title": title,
                "body": target.message,
                "url": target.link_url,
            }
        )

    @event.listens_for(Session, "after_commit")
    def _dispatch_after_commit(session):
        pending = session.info.pop("_pending_push_notifications", [])
        if not pending:
            return
        if not has_app_context() or not is_push_configured():
            return
        if current_app.config.get("DISABLE_PUSH_HOOKS"):
            return

        vapid_priv = current_app.config.get("VAPID_PRIVATE_KEY")
        vapid_sub = current_app.config.get("VAPID_SUBJECT") or "mailto:swapspaceadmin@gmail.com"
        try:
            bind = session.get_bind()
            dispatch_push_notifications(bind, pending, vapid_priv, vapid_sub)
        except Exception:
            # Never break the user's request if an external push endpoint fails.
            pass

    @event.listens_for(Session, "after_rollback")
    def _clear_pending_pushes_on_rollback(session):
        session.info.pop("_pending_push_notifications", None)


def send_admin_broadcast(admin_user_id, title, message, link_url=None, audience="all_active"):
    """
    Create in-app Notification rows (and trigger Web Push on commit) plus an AdminAction
    audit entry for an announcement to users or subscribed push devices.
    """
    clean_title = (title or "SWAPSPACE notice").strip()[:80]
    clean_message = (message or "").strip()[:300]
    safe_link = sanitize_internal_link(link_url)

    if audience == "subscribed":
        sub_user_ids = db.select(PushSubscription.user_id).distinct()
        stmt = db.select(User.id).where(
            User.is_suspended.is_(False),
            User.id.in_(sub_user_ids),
        )
    else:
        audience = "all_active"
        stmt = db.select(User.id).where(User.is_suspended.is_(False))

    recipient_ids = db.session.execute(stmt).scalars().all()
    for uid in recipient_ids:
        notif = Notification(
            user_id=uid,
            message=clean_message,
            link_url=safe_link,
        )
        attach_push_title(notif, clean_title)
        db.session.add(notif)

    db.session.add(
        AdminAction(
            admin_id=admin_user_id,
            action_type="broadcast_notification",
            target_type="broadcast",
            target_id=len(recipient_ids),
            note=f"[{audience}] {clean_title}: {clean_message}"[:300],
        )
    )
    db.session.commit()
    return {
        "audience": audience,
        "recipient_count": len(recipient_ids),
        "link_url": safe_link,
    }


def run_due_and_overdue_reminders(today_ist=None):
    """
    Create idempotent daily in-app + push notifications for approved/handed-over
    borrow requests whose end_date is today (due-today) or earlier (overdue).
    """
    if today_ist is None:
        today_ist = datetime.now(timezone.utc).astimezone(get_ist_timezone()).date()

    candidates = (
        db.session.execute(
            db.select(BorrowRequest)
            .options(
                selectinload(BorrowRequest.item).selectinload(Item.owner),
                selectinload(BorrowRequest.borrower),
            )
            .where(
                BorrowRequest.status.in_(("approved", "handed_over")),
                BorrowRequest.end_date <= today_ist,
                db.or_(
                    BorrowRequest.last_reminder_date.is_(None),
                    BorrowRequest.last_reminder_date < today_ist,
                ),
            )
        )
        .scalars()
        .all()
    )

    due_today_count = 0
    overdue_count = 0
    notifications_queued = 0

    for req in candidates:
        item = req.item
        borrower = req.borrower
        owner = item.owner if item is not None else None
        if item is None or borrower is None or owner is None:
            continue

        link = f"/borrow/requests/{req.id}"
        if req.end_date == today_ist:
            due_today_count += 1
            if req.status == "handed_over":
                borrower_title = "Return due today"
                borrower_msg = f"Reminder: '{item.title}' is due back today."
                owner_title = "Return due today"
                owner_msg = f"Reminder: '{item.title}' with {borrower.name} is due back today."
            else:
                borrower_title = "Borrow period ends today"
                borrower_msg = f"Approved borrow for '{item.title}' ends today ({today_ist.strftime('%d %b')})."
                owner_title = "Approved borrow ends today"
                owner_msg = f"Approved booking for '{item.title}' with {borrower.name} ends today."
        else:
            overdue_count += 1
            days_overdue = (today_ist - req.end_date).days
            day_word = "day" if days_overdue == 1 else "days"
            borrower_title = "Overdue return reminder"
            borrower_msg = (
                f"Overdue by {days_overdue} {day_word}: please return '{item.title}' to {owner.name}."
            )
            owner_title = "Overdue item reminder"
            owner_msg = (
                f"'{item.title}' borrowed by {borrower.name} is {days_overdue} {day_word} overdue."
            )

        if not borrower.is_suspended:
            notif_b = Notification(
                user_id=borrower.id,
                message=borrower_msg[:300],
                link_url=link,
            )
            attach_push_title(notif_b, borrower_title)
            db.session.add(notif_b)
            notifications_queued += 1

        if not owner.is_suspended:
            notif_o = Notification(
                user_id=owner.id,
                message=owner_msg[:300],
                link_url=link,
            )
            attach_push_title(notif_o, owner_title)
            db.session.add(notif_o)
            notifications_queued += 1

        req.last_reminder_date = today_ist

    db.session.commit()
    return {
        "date_ist": today_ist.isoformat(),
        "requests_checked": len(candidates),
        "due_today": due_today_count,
        "overdue": overdue_count,
        "notifications_queued": notifications_queued,
    }
