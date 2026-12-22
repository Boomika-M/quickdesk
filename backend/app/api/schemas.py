"""What the API accepts and what it sends back (input validation and JSON).

Pydantic checks every request body before our code runs. Unknown fields are
refused (extra="forbid"), and text is trimmed before its length is checked.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Priority = Literal["Low", "Medium", "High", "Critical"]
Status = Literal["Open", "InProgress", "Resolved", "Closed"]
SortOption = Literal["newest", "oldest", "priority"]


def text(min_length, max_length):
    return Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=min_length, max_length=max_length
        ),
    ]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(Strict):
    email: text(3, 254)
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class NewTicket(Strict):
    title: text(5, 200)
    description: text(20, 5000)
    category_id: Annotated[int, Field(gt=0)]
    priority: Priority = "Medium"


class TicketChange(Strict):
    status: Status | None = None
    assignee_id: Annotated[int, Field(gt=0)] | None = None

    @model_validator(mode="after")
    def needs_one_change(self):
        if self.status is None and self.assignee_id is None:
            raise ValueError("Send status, assignee_id or both")
        return self


class NewComment(Strict):
    body: text(1, 2000)


class NewCategory(Strict):
    name: text(2, 50)
    parent_id: Annotated[int, Field(gt=0)] | None = None


# ---------- turning objects into JSON ----------


def time_text(value):
    return None if value is None else value.isoformat()


def user_to_dict(user):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


def ticket_to_dict(ticket, names, categories):
    """names and categories are {id: name} lookups from the repository."""
    return {
        "id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "category_id": ticket.category_id,
        "category": categories.get(ticket.category_id),
        "priority": ticket.priority,
        "status": ticket.status,
        "requester_id": ticket.requester_id,
        "requester": names.get(ticket.requester_id),
        "assignee_id": ticket.assignee_id,
        "assignee": names.get(ticket.assignee_id),
        "created_at": time_text(ticket.created_at),
        "resolved_at": time_text(ticket.resolved_at),
        "allowed_next_statuses": ticket.allowed_next_statuses(),
    }


def comment_to_dict(comment):
    return {
        "id": comment["id"],
        "author_id": comment["author_id"],
        "author": comment["author_name"],
        "body": comment["body"],
        "created_at": comment["created_at"].replace(" ", "T"),
    }


def event_to_dict(event):
    return {
        "text": event.text,
        "actor_id": event.actor_id,
        "created_at": time_text(event.created_at),
    }


def action_to_dict(action):
    return {
        "kind": action.kind,
        "ticket_id": action.ticket_id,
        "old_value": action.old_value,
        "new_value": action.new_value,
        "text": action.describe(),
    }
