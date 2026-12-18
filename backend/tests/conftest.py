"""Shared test data: the six sample tickets from Section 6.1 of the project PDF."""

from datetime import datetime

import pytest

from app.domain.tickets import Ticket

DEV, ASHA, MEENA = 1, 2, 3
KIRAN, LATHA = 12, 13
NETWORK, HARDWARE, SOFTWARE = 1, 2, 3


@pytest.fixture
def sample_tickets():
    return [
        Ticket(
            ticket_id=1,
            title="VPN not connecting",
            description="The VPN client fails to connect from home.",
            category_id=NETWORK,
            priority="High",
            requester_id=DEV,
            assignee_id=KIRAN,
            status="Open",
            created_at=datetime(2026, 12, 1, 9, 0),
        ),
        Ticket(
            ticket_id=2,
            title="Laptop battery drains fast",
            description="The battery drops to zero within one hour.",
            category_id=HARDWARE,
            priority="High",
            requester_id=ASHA,
            assignee_id=LATHA,
            status="InProgress",
            created_at=datetime(2026, 12, 1, 10, 30),
        ),
        Ticket(
            ticket_id=3,
            title="Printer jam on floor 2",
            description="The floor 2 printer jams on every large print job.",
            category_id=HARDWARE,
            priority="Low",
            requester_id=MEENA,
            status="Open",
            created_at=datetime(2026, 12, 2, 11, 15),
        ),
        Ticket(
            ticket_id=4,
            title="Cannot open Excel files",
            description="Excel shows an error whenever a workbook is opened.",
            category_id=SOFTWARE,
            priority="Medium",
            requester_id=ASHA,
            assignee_id=KIRAN,
            status="Resolved",
            created_at=datetime(2026, 11, 28, 14, 0),
            resolved_at=datetime(2026, 11, 29, 10, 0),
        ),
        Ticket(
            ticket_id=5,
            title="Email sync failing",
            description="New email does not arrive on the phone or laptop.",
            category_id=SOFTWARE,
            priority="Critical",
            requester_id=DEV,
            status="Open",
            created_at=datetime(2026, 12, 2, 8, 45),
        ),
        Ticket(
            ticket_id=6,
            title="Monitor flickering",
            description="The second monitor flickers every few seconds.",
            category_id=HARDWARE,
            priority="Medium",
            requester_id=MEENA,
            assignee_id=LATHA,
            status="Resolved",
            created_at=datetime(2026, 11, 30, 9, 0),
            resolved_at=datetime(2026, 12, 1, 9, 0),
        ),
    ]
