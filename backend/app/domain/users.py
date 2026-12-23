"""User classes for QuickDesk (requirements P1 and P2)."""

import functools

import bcrypt

# What each kind of user is allowed to do.
COMMON_ACTIONS = frozenset({"view_own_tickets", "add_comment"})
EMPLOYEE_ACTIONS = frozenset({"create_ticket"})
AGENT_ACTIONS = frozenset(
    {
        "view_all_tickets",
        "view_queue",
        "take_next",
        "change_status",
        "assign_ticket",
        "undo",
    }
)
ADMIN_ACTIONS = AGENT_ACTIONS | {"view_reports", "manage_categories"}


def hash_password(plain_password, rounds=12):
    """Return a bcrypt hash (as text) for a plain password."""
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt(rounds))
    return hashed.decode("utf-8")


@functools.cache
def _dummy_hash():
    """A hash of a random throwaway value, made once on first use."""
    return bcrypt.hashpw(bcrypt.gensalt(), bcrypt.gensalt(12))


def waste_password_check(plain_password):
    """Do a bcrypt check that always fails, for logins with an unknown email.

    Without it, an unknown email answers much faster than a wrong password
    (no bcrypt work), so someone could find out which emails exist by timing
    the replies. Always returns False.
    """
    bcrypt.checkpw(plain_password.encode("utf-8"), _dummy_hash())
    return False


class User:
    """Base class for everyone who logs in to QuickDesk."""

    role = "user"

    def __init__(self, user_id, name, email, password_hash):
        self.id = user_id
        self.name = name
        self.email = email
        self.__password_hash = password_hash  # private: never read from outside

    def check_password(self, plain_password):
        """Return True if the plain password matches the stored hash."""
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            self.__password_hash.encode("utf-8"),
        )

    def can_do(self, action):
        """Actions every logged-in user can do. Subclasses add their own."""
        return action in COMMON_ACTIONS

    def __repr__(self):
        return f"{type(self).__name__}(id={self.id}, name={self.name!r})"


class Employee(User):
    role = "employee"

    def can_do(self, action):
        return action in EMPLOYEE_ACTIONS or super().can_do(action)


class Agent(User):
    role = "agent"

    def can_do(self, action):
        return action in AGENT_ACTIONS or super().can_do(action)


class Admin(User):
    role = "admin"

    def can_do(self, action):
        return action in ADMIN_ACTIONS or super().can_do(action)
