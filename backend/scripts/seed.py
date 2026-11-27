"""
Seed Sales CRM demo data (fictional only).

Targets: 25 contacts, 10 companies, 15 leads, 12 deals across stages,
30 activities/tasks combined; demo org with Admin / Sales Manager / Sales Rep.

Usage (from backend/):
  python -m scripts.seed
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

# Allow `python scripts/seed.py` from backend/
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import delete, func, select

from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import (
    Activity,
    ActivityType,
    AuditEvent,
    Company,
    ConnectorApiKey,
    Contact,
    Deal,
    Lead,
    LeadSource,
    LeadStatus,
    Organization,
    Pipeline,
    PipelineStage,
    SavedView,
    Tag,
    Task,
    TaskPriority,
    TaskStatus,
    User,
    UserRole,
)

DEMO_PASSWORD = "demo"

FIRST_NAMES = [
    "Ava", "Noah", "Mia", "Liam", "Zoe", "Ethan", "Chloe", "Owen",
    "Luna", "Caleb", "Nora", "Isaac", "Ruby", "Jonah", "Eliza", "Miles",
    "Ivy", "Theo", "Clara", "Felix", "Siena", "Hugo", "Vera", "Quinn", "Jade",
]
LAST_NAMES = [
    "Hart", "Brooks", "Nguyen", "Patel", "Garcia", "Kim", "Ali", "Singh",
    "Costa", "Keller", "Walsh", "Diaz", "Chen", "Ross", "Meyer", "Park",
    "Torres", "Reed", "Bailey", "Cruz", "Shah", "Owen", "Lane", "Voss", "Bell",
]

COMPANY_SPECS = [
    ("Northwind Fabrication", "northwindfab.example", "Manufacturing"),
    ("Cedar Peak Consulting", "cedarpeak.example", "Professional Services"),
    ("Bright Harbor Logistics", "brightharbor.example", "Logistics"),
    ("Summit Dental Group", "summitdental.example", "Healthcare"),
    ("Maple & Co Retail", "mapleco.example", "Retail"),
    ("Horizon Solar Partners", "horizonsolar.example", "Energy"),
    ("Blue River Software", "blueriversoft.example", "Software"),
    ("Pinecrest Property Mgmt", "pinecrestpm.example", "Real Estate"),
    ("Atlas Field Services", "atlasfield.example", "Field Services"),
    ("Lumen Marketing Studio", "lumenstudio.example", "Marketing"),
]

LEAD_TITLES = [
    "Website redesign inquiry",
    "Annual maintenance contract",
    "Pilot integration project",
    "Warehouse expansion support",
    "Q2 training workshop",
    "CRM onboarding package",
    "Security assessment lead",
    "Mobile app discovery",
    "Data cleanup engagement",
    "Support retainer interest",
    "Multi-site rollout",
    "Custom reporting package",
    "Partner channel intro",
    "Renewal upsell conversation",
    "Compliance audit assist",
]

DEAL_NAMES = [
    "Northwind Fabrication — Ops Suite",
    "Cedar Peak — Advisory Retainer",
    "Bright Harbor — TMS Pilot",
    "Summit Dental — Patient CRM",
    "Maple & Co — POS Integration",
    "Horizon Solar — Lead Capture",
    "Blue River — Enterprise Seats",
    "Pinecrest — Resident Portal",
    "Atlas Field — Dispatch Pack",
    "Lumen Studio — Analytics Add-on",
    "Northwind — Spare Parts Portal",
    "Cedar Peak — Team Expansion",
]

STAGE_DEFS = [
    ("New", 0, 10, False, False),
    ("Qualified", 1, 25, False, False),
    ("Proposal", 2, 50, False, False),
    ("Negotiation", 3, 75, False, False),
    ("Won", 4, 100, True, False),
    ("Lost", 5, 0, False, True),
]


def _clear_org_data(db, org_ids: list) -> None:
    # Delete in dependency-safe order
    for model in (
        AuditEvent,
        SavedView,
        ConnectorApiKey,
        Task,
        Activity,
        Deal,
        Lead,
        Contact,
        Company,
    ):
        db.execute(delete(model).where(model.organization_id.in_(org_ids)))
    db.execute(delete(Tag).where(Tag.organization_id.in_(org_ids)))
    db.execute(delete(LeadSource).where(LeadSource.organization_id.in_(org_ids)))
    db.execute(
        delete(PipelineStage).where(PipelineStage.organization_id.in_(org_ids))
    )
    db.execute(delete(Pipeline).where(Pipeline.organization_id.in_(org_ids)))
    db.execute(delete(User).where(User.organization_id.in_(org_ids)))
    db.execute(delete(Organization).where(Organization.id.in_(org_ids)))
    db.commit()


def seed() -> None:
    db = SessionLocal()
    try:
        existing = db.scalars(
            select(Organization).where(
                Organization.slug.in_(["acme-services", "other-tenant"])
            )
        ).all()
        if existing:
            print("Re-seeding: clearing previous demo organizations…")
            _clear_org_data(db, [o.id for o in existing])

        now = datetime.now(UTC)
        pwd = hash_password(DEMO_PASSWORD)

        primary = Organization(
            name="Acme Field Services (Demo)",
            slug="acme-services",
        )
        other = Organization(
            name="Other Tenant LLC (Isolation)",
            slug="other-tenant",
        )
        db.add_all([primary, other])
        db.flush()

        admin = User(
            organization_id=primary.id,
            email="demo@salescrm.local",
            full_name="Dana Admin",
            password_hash=pwd,
            role=UserRole.ADMIN.value,
        )
        manager = User(
            organization_id=primary.id,
            email="manager@salescrm.local",
            full_name="Morgan Manager",
            password_hash=pwd,
            role=UserRole.SALES_MANAGER.value,
        )
        rep = User(
            organization_id=primary.id,
            email="rep@salescrm.local",
            full_name="Riley Rep",
            password_hash=pwd,
            role=UserRole.SALES_REP.value,
        )
        other_user = User(
            organization_id=other.id,
            email="other@salescrm.local",
            full_name="Oliver Other",
            password_hash=pwd,
            role=UserRole.ADMIN.value,
        )
        db.add_all([admin, manager, rep, other_user])
        db.flush()

        owners = [admin, manager, rep]
        sources = [
            LeadSource(
                organization_id=primary.id,
                name=name,
                description=desc,
            )
            for name, desc in [
                ("Website", "Inbound website form"),
                ("Referral", "Partner / customer referral"),
                ("Conference", "Trade show / conference"),
                ("Cold outreach", "Outbound prospecting"),
            ]
        ]
        db.add_all(sources)
        db.flush()

        tags = [
            Tag(organization_id=primary.id, name=n, color=c)
            for n, c in [
                ("Hot", "#c45c26"),
                ("Enterprise", "#2f5d50"),
                ("SMB", "#3b6ea5"),
                ("Renewal", "#6b4f9a"),
            ]
        ]
        db.add_all(tags)
        db.flush()

        pipeline = Pipeline(
            organization_id=primary.id,
            name="Default Sales Pipeline",
            is_default=True,
        )
        db.add(pipeline)
        db.flush()

        stages: list[PipelineStage] = []
        for name, position, probability, is_won, is_lost in STAGE_DEFS:
            stage = PipelineStage(
                organization_id=primary.id,
                pipeline_id=pipeline.id,
                name=name,
                position=position,
                probability=probability,
                is_won=is_won,
                is_lost=is_lost,
            )
            stages.append(stage)
        db.add_all(stages)
        db.flush()

        companies: list[Company] = []
        for i, (name, domain, industry) in enumerate(COMPANY_SPECS):
            companies.append(
                Company(
                    organization_id=primary.id,
                    name=name,
                    domain=domain,
                    industry=industry,
                    phone=f"+1-555-010{i:02d}",
                    website=f"https://{domain}",
                    address=f"{100 + i} Demo Street, Suite {i + 1}",
                    notes="Fictional seed company.",
                )
            )
        db.add_all(companies)
        db.flush()

        # Isolation tenant sample company/contact
        other_company = Company(
            organization_id=other.id,
            name="Isolated Corp",
            domain="isolated.example",
            industry="Other",
            notes="Must never appear in Acme tenant lists.",
        )
        db.add(other_company)
        db.flush()
        other_contact = Contact(
            organization_id=other.id,
            company_id=other_company.id,
            owner_user_id=other_user.id,
            first_name="Isolated",
            last_name="Contact",
            email="isolated@other.example",
            phone="+1-555-0199",
            title="CEO",
        )
        db.add(other_contact)

        contacts: list[Contact] = []
        for i in range(25):
            contacts.append(
                Contact(
                    organization_id=primary.id,
                    company_id=companies[i % len(companies)].id,
                    owner_user_id=owners[i % len(owners)].id,
                    first_name=FIRST_NAMES[i],
                    last_name=LAST_NAMES[i],
                    email=f"{FIRST_NAMES[i].lower()}.{LAST_NAMES[i].lower()}@example.com",
                    phone=f"+1-555-02{i:02d}",
                    title=["Buyer", "Ops Lead", "Founder", "Manager", "Director"][i % 5],
                    notes="Fictional seed contact.",
                )
            )
        db.add_all(contacts)
        db.flush()

        # Intentional duplicates for M4 review/merge demos (never auto-deleted)
        dup_email = Contact(
            organization_id=primary.id,
            company_id=companies[0].id,
            owner_user_id=admin.id,
            first_name="Ava",
            last_name="Hart Duplicate",
            email=contacts[0].email,  # same email as Ava Hart
            phone="+1-555-0298",
            title="Buyer (duplicate email)",
            notes="Seed duplicate by email — review/merge in M4 demo.",
        )
        dup_phone = Contact(
            organization_id=primary.id,
            company_id=companies[1].id,
            owner_user_id=admin.id,
            first_name="Noah",
            last_name="Brooks Alt",
            email="noah.brooks.alt@example.com",
            phone=contacts[1].phone,  # same phone as Noah Brooks
            title="Ops Lead (duplicate phone)",
            notes="Seed duplicate by phone — review/merge in M4 demo.",
        )
        db.add_all([dup_email, dup_phone])
        db.flush()
        contacts.extend([dup_email, dup_phone])

        leads: list[Lead] = []
        for i in range(15):
            lead = Lead(
                organization_id=primary.id,
                company_id=companies[i % len(companies)].id,
                contact_id=contacts[i].id,
                source_id=sources[i % len(sources)].id,
                owner_user_id=owners[i % len(owners)].id,
                title=LEAD_TITLES[i],
                status=[
                    LeadStatus.NEW.value,
                    LeadStatus.CONTACTED.value,
                    LeadStatus.QUALIFIED.value,
                    LeadStatus.DISQUALIFIED.value,
                    LeadStatus.CONVERTED.value,
                ][i % 5],
                notes=f"Seed lead notes #{i + 1}.",
            )
            lead.tags.append(tags[i % len(tags)])
            leads.append(lead)
        db.add_all(leads)
        db.flush()

        # 12 deals across all 6 stages (2 each); varied won/lost reasons for M6 charts
        won_reasons = ["Closed after demo", "Signed annual contract", "Closed after demo"]
        lost_reasons = ["Budget freeze", "Budget cut", "Chose competitor"]
        won_i = 0
        lost_i = 0
        deals: list[Deal] = []
        for i in range(12):
            stage = stages[i % len(stages)]
            won_reason = None
            lost_reason = None
            if stage.is_won:
                won_reason = won_reasons[won_i % len(won_reasons)]
                won_i += 1
            elif stage.is_lost:
                lost_reason = lost_reasons[lost_i % len(lost_reasons)]
                lost_i += 1
            deals.append(
                Deal(
                    organization_id=primary.id,
                    pipeline_id=pipeline.id,
                    stage_id=stage.id,
                    company_id=companies[i % len(companies)].id,
                    contact_id=contacts[i].id,
                    owner_user_id=owners[i % len(owners)].id,
                    name=DEAL_NAMES[i],
                    amount=Decimal(str(5000 + i * 1250)),
                    currency="USD",
                    probability=stage.probability,
                    expected_close_date=date.today() + timedelta(days=14 + i * 7),
                    won_reason=won_reason,
                    lost_reason=lost_reason,
                )
            )
        db.add_all(deals)
        db.flush()

        db.add_all(
            [
                SavedView(
                    organization_id=primary.id,
                    owner_user_id=admin.id,
                    name="Qualified leads",
                    entity_type="leads",
                    filters_json=json.dumps({"status": "qualified"}),
                    sort=None,
                    is_default=False,
                ),
                SavedView(
                    organization_id=primary.id,
                    owner_user_id=admin.id,
                    name="Open deals",
                    entity_type="deals",
                    filters_json=json.dumps({"search": ""}),
                    sort=None,
                    is_default=False,
                ),
            ]
        )

        # Backdate a few open deals so Next-best-action Inbox can show stale deals.
        stale_cutoff = now - timedelta(days=20)
        for deal in deals:
            stage = next(s for s in stages if s.id == deal.stage_id)
            if stage.is_won or stage.is_lost:
                continue
            # Even indices typically lack seed activities (activities use odd i → deal).
            if deals.index(deal) % 2 == 0:
                deal.created_at = stale_cutoff
                deal.updated_at = stale_cutoff

        activities: list[Activity] = []
        activity_types = [
            ActivityType.CALL,
            ActivityType.MEETING,
            ActivityType.EMAIL,
            ActivityType.NOTE,
        ]
        for i in range(18):
            activities.append(
                Activity(
                    organization_id=primary.id,
                    actor_user_id=owners[i % len(owners)].id,
                    lead_id=leads[i % len(leads)].id if i % 2 == 0 else None,
                    deal_id=deals[i % len(deals)].id if i % 2 == 1 else None,
                    contact_id=contacts[i % len(contacts)].id,
                    company_id=companies[i % len(companies)].id,
                    activity_type=activity_types[i % 4].value,
                    subject=f"Seed activity {i + 1}",
                    body=f"Fictional activity log entry #{i + 1}.",
                    occurred_at=now - timedelta(days=i, hours=i),
                )
            )
        db.add_all(activities)

        tasks: list[Task] = []
        for i in range(12):
            due = now + timedelta(days=i - 3)
            status = TaskStatus.OPEN.value if i < 9 else TaskStatus.COMPLETED.value
            tasks.append(
                Task(
                    organization_id=primary.id,
                    assignee_user_id=owners[i % len(owners)].id,
                    created_by_user_id=admin.id,
                    lead_id=leads[i % len(leads)].id if i % 2 == 0 else None,
                    deal_id=deals[i % len(deals)].id if i % 2 == 1 else None,
                    contact_id=contacts[i % len(contacts)].id,
                    title=f"Follow up #{i + 1}",
                    description="Fictional seed task.",
                    due_at=due,
                    priority=[
                        TaskPriority.LOW.value,
                        TaskPriority.MEDIUM.value,
                        TaskPriority.HIGH.value,
                    ][i % 3],
                    status=status,
                    completed_at=now if status == TaskStatus.COMPLETED.value else None,
                )
            )
        db.add_all(tasks)

        db.add(
            AuditEvent(
                organization_id=primary.id,
                actor_user_id=admin.id,
                entity_type="seed",
                entity_id=primary.id,
                action="seed_completed",
                summary="Demo seed loaded for Acme Field Services",
                details_json='{"fictional": true}',
            )
        )

        db.commit()

        counts = {
            "contacts": db.scalar(
                select(func.count())
                .select_from(Contact)
                .where(Contact.organization_id == primary.id)
            ),
            "companies": db.scalar(
                select(func.count())
                .select_from(Company)
                .where(Company.organization_id == primary.id)
            ),
            "leads": db.scalar(
                select(func.count())
                .select_from(Lead)
                .where(Lead.organization_id == primary.id)
            ),
            "deals": db.scalar(
                select(func.count())
                .select_from(Deal)
                .where(Deal.organization_id == primary.id)
            ),
            "activities": db.scalar(
                select(func.count())
                .select_from(Activity)
                .where(Activity.organization_id == primary.id)
            ),
            "tasks": db.scalar(
                select(func.count())
                .select_from(Task)
                .where(Task.organization_id == primary.id)
            ),
        }

        print("Seed complete.")
        print(f"  Organization: {primary.name} ({primary.slug})")
        print(
            f"  Users: demo@salescrm.local (admin), "
            f"manager@salescrm.local (sales_manager), "
            f"rep@salescrm.local (sales_rep) — password: {DEMO_PASSWORD}"
        )
        print(f"  Isolation org: {other.name} (other@salescrm.local / {DEMO_PASSWORD})")
        for k, v in counts.items():
            print(f"  {k}: {v}")
        print(
            f"  activities+tasks: "
            f"{(counts['activities'] or 0) + (counts['tasks'] or 0)}"
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    seed()


if __name__ == "__main__":
    main()
