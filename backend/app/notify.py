"""In-app notifications plus a matching email."""
from sqlalchemy.orm import Session

from .mailer import send_mail
from .models import Notification, User


def notify(db: Session, user: User | None, title: str, body: str | None = None, link: str | None = None, email: bool = True) -> None:
    if not user:
        return
    db.add(Notification(user_id=user.id, title=title, body=body, link=link))
    if email:
        send_mail(user.email, f"Qanoon Saathi: {title}", f"Hello {user.full_name},\n\n{title}\n{body or ''}\n\nOpen Qanoon Saathi to see the details.")
