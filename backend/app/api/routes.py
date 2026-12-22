"""The REST endpoints from Section 6.4 of the project PDF.

Each endpoint only: reads the request, calls the service layer, and turns the
result into JSON. Role checks happen in the service layer on the server, so
hiding a button in React is never the only protection.
"""

from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api import schemas
from app.api.dependencies import Connection, CurrentUser, State
from app.api.tokens import create_token
from app.db import repository
from app.domain.exceptions import PermissionDeniedError
from app.services import ticket_service as service

router = APIRouter(prefix="/api")


def _lookups(connection):
    return repository.user_names(connection), repository.category_names(connection)


def _ticket_json(connection, ticket):
    names, categories = _lookups(connection)
    return schemas.ticket_to_dict(ticket, names, categories)


# ---------- login ----------


@router.post("/auth/login")
def login(body: schemas.LoginRequest, request: Request, connection: Connection):
    user = service.login(connection, body.email, body.password)
    settings = request.app.state.settings
    token = create_token(user.id, settings.secret_key, settings.token_hours)
    return {"token": token, "user": schemas.user_to_dict(user)}


@router.get("/auth/me")
def me(user: CurrentUser):
    """Who the token belongs to. React calls this after a page reload."""
    return schemas.user_to_dict(user)


# ---------- tickets ----------


@router.get("/tickets")
def list_tickets(
    user: CurrentUser,
    connection: Connection,
    status: schemas.Status | None = None,
    priority: schemas.Priority | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    sort: schemas.SortOption = "newest",
):
    tickets = service.list_tickets(
        user, connection, status=status, priority=priority, search=q, sort=sort
    )
    names, categories = _lookups(connection)
    return [schemas.ticket_to_dict(ticket, names, categories) for ticket in tickets]


@router.post("/tickets", status_code=201)
def create_ticket(
    body: schemas.NewTicket, user: CurrentUser, connection: Connection, state: State
):
    ticket = service.create_ticket(
        user,
        connection,
        state,
        body.title,
        body.description,
        body.category_id,
        body.priority,
    )
    return _ticket_json(connection, ticket)


@router.get("/tickets/{ticket_id}")
def ticket_detail(ticket_id: int, user: CurrentUser, connection: Connection):
    ticket, comments = service.get_ticket_detail(user, connection, ticket_id)
    result = _ticket_json(connection, ticket)
    result["comments"] = [schemas.comment_to_dict(comment) for comment in comments]
    return result


@router.patch("/tickets/{ticket_id}")
def change_ticket(
    ticket_id: int,
    body: schemas.TicketChange,
    user: CurrentUser,
    connection: Connection,
    state: State,
):
    ticket = service.update_ticket(
        user,
        connection,
        state,
        ticket_id,
        status=body.status,
        assignee_id=body.assignee_id,
    )
    return _ticket_json(connection, ticket)


@router.post("/tickets/{ticket_id}/comments", status_code=201)
def add_comment(
    ticket_id: int,
    body: schemas.NewComment,
    user: CurrentUser,
    connection: Connection,
    state: State,
):
    comment = service.add_comment(user, connection, state, ticket_id, body.body)
    return schemas.comment_to_dict(comment)


@router.get("/tickets/{ticket_id}/history")
def ticket_history(ticket_id: int, user: CurrentUser, connection: Connection):
    trail = service.ticket_history(user, connection, ticket_id)
    return {
        "ticket_id": ticket_id,
        "events": [schemas.event_to_dict(event) for event in trail.events()],
        "timeline": trail.timeline_text(),
    }


# ---------- agent area ----------


@router.get("/agent/next")
def next_ticket(user: CurrentUser, connection: Connection):
    ticket, waiting = service.next_ticket(user, connection)
    return {
        "ticket": None if ticket is None else _ticket_json(connection, ticket),
        "waiting": waiting,
    }


@router.post("/agent/undo")
def undo(user: CurrentUser, connection: Connection, state: State):
    action, ticket = service.undo(user, connection, state)
    return {
        "undone": schemas.action_to_dict(action),
        "ticket": _ticket_json(connection, ticket),
    }


@router.get("/agent/actions")
def recent_actions(user: CurrentUser, state: State):
    """The agent's undo stack, oldest first (shown on the dashboard)."""
    if not user.can_do("undo"):
        raise PermissionDeniedError("Only agents can undo")
    return [
        schemas.action_to_dict(action) for action in service.undo_history(user, state)
    ]


@router.get("/agents")
def agents(user: CurrentUser, connection: Connection):
    """Agents a ticket can be assigned to."""
    if not user.can_do("assign_ticket"):
        raise PermissionDeniedError("Only agents can assign tickets")
    return repository.list_agents(connection)


# ---------- categories and reports ----------


@router.get("/categories/tree")
def category_tree(user: CurrentUser, connection: Connection):
    return service.category_tree(connection)


@router.post("/categories", status_code=201)
def add_category(body: schemas.NewCategory, user: CurrentUser, connection: Connection):
    category_id = service.add_category(user, connection, body.name, body.parent_id)
    return {"id": category_id, "name": body.name, "parent_id": body.parent_id}


@router.get("/reports/summary")
def report_summary(user: CurrentUser, connection: Connection):
    return service.report_summary(user, connection)
