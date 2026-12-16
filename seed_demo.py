"""
TEMPORARY local demo seeder for SWAPSPACE (local development test data only).

Refuses to run unless APP_ENV=development.
All accounts use @example.com emails and the documented local-only test
password: SwapTest123!
Delete or reset test records before conducting real user trials.
"""

from datetime import date, timedelta
from decimal import Decimal
import sys

from werkzeug.security import generate_password_hash

from app import create_app
from extensions import db
from models import BorrowRequest, Item, Notification, Report, Review, User

LOCAL_DEMO_PASSWORD = "SwapTest123!"


def seed_demo_data(target_app=None):
    """Populate realistic sample data across Indian cities for local development testing."""
    app = target_app or create_app()

    if app.config.get("APP_ENV") != "development":
        print("Refusing to run seed_demo.py: APP_ENV must be set to 'development'.")
        return 1

    with app.app_context():
        existing_admin = db.session.execute(
            db.select(User).where(User.email == "admin@example.com")
        ).scalar_one_or_none()
        if existing_admin is not None:
            print("Demo data already exists (admin@example.com found). Skipping.")
            return 0

        pw_hash = generate_password_hash(LOCAL_DEMO_PASSWORD)

        admin = User(
            name="Admin Coordinator",
            email="admin@example.com",
            password_hash=pw_hash,
            state_ut="Karnataka",
            district="Bengaluru Urban",
            area_label="Indiranagar",
            pincode="560038",
            latitude=Decimal("12.978400"),
            longitude=Decimal("77.640800"),
            role="admin",
        )
        ananya = User(
            name="Ananya Rao",
            email="ananya@example.com",
            password_hash=pw_hash,
            phone="+91 9845011111",
            state_ut="Karnataka",
            district="Bengaluru Urban",
            house_flat="Flat 201",
            street="100 Feet Road",
            area_label="Indiranagar",
            pincode="560038",
            latitude=Decimal("12.978400"),
            longitude=Decimal("77.640800"),
        )
        rohan = User(
            name="Rohan Nair",
            email="rohan@example.com",
            password_hash=pw_hash,
            phone="+91 9845022222",
            state_ut="Karnataka",
            district="Bengaluru Urban",
            house_flat="No. 14",
            street="8th Main Road",
            area_label="Koramangala",
            pincode="560034",
            latitude=Decimal("12.935200"),
            longitude=Decimal("77.624500"),
        )
        meera = User(
            name="Meera Kulkarni",
            email="meera@example.com",
            password_hash=pw_hash,
            phone="+91 9845033333",
            state_ut="Maharashtra",
            district="Pune",
            house_flat="B-12",
            street="Paud Road",
            area_label="Kothrud",
            pincode="411038",
            latitude=Decimal("18.507400"),
            longitude=Decimal("73.807700"),
        )
        karthik = User(
            name="Karthik Iyer",
            email="karthik@example.com",
            password_hash=pw_hash,
            phone="+91 9845044444",
            state_ut="Tamil Nadu",
            district="Chennai",
            house_flat="No. 9",
            street="2nd Avenue",
            area_label="Adyar",
            pincode="600020",
            latitude=Decimal("13.001200"),
            longitude=Decimal("80.256500"),
        )

        db.session.add_all([admin, ananya, rohan, meera, karthik])
        db.session.flush()

        items = [
            Item(
                owner_id=ananya.id,
                title="Cordless Drill (12V with bit set)",
                description="Handy for apartment furniture fixes and DIY hardware projects. Includes charger.",
                category="Tools",
                condition="like_new",
                mode="paid",
                price_per_day=Decimal("150.00"),
                state_ut="Karnataka",
                district="Bengaluru Urban",
                house_flat="Flat 201",
                street="100 Feet Road",
                area_label="Indiranagar",
                pincode="560038",
                latitude=Decimal("12.978400"),
                longitude=Decimal("77.640800"),
                status="active",
            ),
            Item(
                owner_id=ananya.id,
                title="Engineering Textbooks (DSA, OS, Networks)",
                description="Clean reference books for semester exam prep and technical interviews.",
                category="Books",
                condition="good",
                mode="free",
                state_ut="Karnataka",
                district="Bengaluru Urban",
                house_flat="Flat 201",
                street="100 Feet Road",
                area_label="Indiranagar",
                pincode="560038",
                latitude=Decimal("12.978400"),
                longitude=Decimal("77.640800"),
                status="active",
            ),
            Item(
                owner_id=rohan.id,
                title="Portable Mini Projector (HDMI)",
                description="Great for club demos or weekend movie nights. Comes with power and HDMI cables.",
                category="Electronics",
                condition="good",
                mode="paid",
                price_per_day=Decimal("250.00"),
                state_ut="Karnataka",
                district="Bengaluru Urban",
                house_flat="No. 14",
                street="8th Main Road",
                area_label="Koramangala",
                pincode="560034",
                latitude=Decimal("12.935200"),
                longitude=Decimal("77.624500"),
                status="active",
            ),
            Item(
                owner_id=rohan.id,
                title="4-Socket Heavy-Duty Extension Board",
                description="5-metre cord, surge protected. Useful for workshops and weekend projects.",
                category="Household",
                condition="good",
                mode="free",
                state_ut="Karnataka",
                district="Bengaluru Urban",
                house_flat="No. 14",
                street="8th Main Road",
                area_label="HSR Layout",
                pincode="560102",
                latitude=Decimal("12.912100"),
                longitude=Decimal("77.644600"),
                status="active",
            ),
            Item(
                owner_id=meera.id,
                title="DSLR Camera (18-55mm Kit Lens)",
                description="Beginner-friendly DSLR for event coverage and weekend photography practice.",
                category="Electronics",
                condition="like_new",
                mode="paid",
                price_per_day=Decimal("350.00"),
                state_ut="Maharashtra",
                district="Pune",
                house_flat="B-12",
                street="Paud Road",
                area_label="Kothrud",
                pincode="411038",
                latitude=Decimal("18.507400"),
                longitude=Decimal("73.807700"),
                status="active",
            ),
            Item(
                owner_id=meera.id,
                title="Badminton Racket with Cover",
                description="Lightweight graphite racket in good string tension for evening court games.",
                category="Sports",
                condition="like_new",
                mode="free",
                state_ut="Maharashtra",
                district="Pune",
                house_flat="B-12",
                street="FC Road",
                area_label="Shivajinagar",
                pincode="411004",
                latitude=Decimal("18.524600"),
                longitude=Decimal("73.841500"),
                status="active",
            ),
            Item(
                owner_id=karthik.id,
                title="2-Person Camping Tent",
                description="Compact dome tent with rain fly and pegs, easy to carry on weekend treks.",
                category="Camping",
                condition="like_new",
                mode="paid",
                price_per_day=Decimal("200.00"),
                state_ut="Tamil Nadu",
                district="Chennai",
                house_flat="No. 9",
                street="2nd Avenue",
                area_label="Adyar",
                pincode="600020",
                latitude=Decimal("13.001200"),
                longitude=Decimal("80.256500"),
                status="active",
            ),
            Item(
                owner_id=karthik.id,
                title="6-Foot Aluminium Step Ladder",
                description="Sturdy folding ladder for home repairs, painting, or wiring setups.",
                category="Household",
                condition="fair",
                mode="paid",
                price_per_day=Decimal("100.00"),
                state_ut="Tamil Nadu",
                district="Chennai",
                house_flat="No. 9",
                street="TTK Road",
                area_label="Alwarpet",
                pincode="600018",
                latitude=Decimal("13.033500"),
                longitude=Decimal("80.253500"),
                status="active",
            ),
        ]
        db.session.add_all(items)
        db.session.flush()

        today = date.today()

        # Three returned requests so Ananya has >= 3 reviews (Trust label visible)
        returned_reqs = []
        for idx, borrower in enumerate([rohan, meera, karthik]):
            req = BorrowRequest(
                item_id=items[0].id,
                borrower_id=borrower.id,
                start_date=today - timedelta(days=15 - idx * 3),
                end_date=today - timedelta(days=14 - idx * 3),
                message="Borrowing for a weekend project.",
                status="returned",
            )
            returned_reqs.append(req)
        db.session.add_all(returned_reqs)
        db.session.flush()

        for req in returned_reqs:
            db.session.add(
                Review(
                    request_id=req.id,
                    reviewer_id=req.borrower_id,
                    reviewee_id=ananya.id,
                    rating=5,
                    comment="Helpful and punctual handover.",
                )
            )

        # One pending request for Ananya's textbooks
        pending_req = BorrowRequest(
            item_id=items[1].id,
            borrower_id=rohan.id,
            start_date=today + timedelta(days=1),
            end_date=today + timedelta(days=3),
            message="Need the OS textbook before Monday internals.",
            status="pending",
        )
        db.session.add(pending_req)
        db.session.flush()

        db.session.add(
            Notification(
                user_id=ananya.id,
                message=f"{rohan.name} requested '{items[1].title}'.",
                link_url=f"/borrow/requests/{pending_req.id}",
            )
        )

        # One open sample report for the admin queue
        db.session.add(
            Report(
                reporter_id=meera.id,
                reported_user_id=karthik.id,
                item_id=items[7].id,
                reason="Inaccurate description",
                details="Sample prototype report to test the admin moderation queue.",
                status="open",
            )
        )

        db.session.commit()
        print("Temporary demo data seeded successfully.")
        print("Demo accounts (@example.com): admin, ananya, rohan, meera, karthik")
        print(f"Local-only demo password: {LOCAL_DEMO_PASSWORD}")
        return 0


if __name__ == "__main__":
    sys.exit(seed_demo_data())
