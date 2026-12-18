"""Notifiers for QuickDesk (requirement P5)."""

from abc import ABC, abstractmethod
from datetime import datetime


class Notifier(ABC):
    """Abstract base: every notifier must be able to send a message to a user."""

    @abstractmethod
    def send(self, user, message):
        """Deliver the message to the user."""


class ConsoleNotifier(Notifier):
    """Prints the message on the screen."""

    def send(self, user, message):
        print(f"[NOTIFY] To {user.name}: {message}")


class FileNotifier(Notifier):
    """Appends the message as one line in a text file."""

    def __init__(self, file_path="notifications.log"):
        self.file_path = file_path

    def send(self, user, message):
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(self.file_path, "a", encoding="utf-8") as handle:
            handle.write(f"{stamp} | {user.name} <{user.email}> | {message}\n")


def notify_users(notifier, users, message):
    """Send one message to many users.

    This function only knows the base idea of a notifier (it has send()).
    It does not care which kind it receives.
    """
    for user in users:
        notifier.send(user, message)
