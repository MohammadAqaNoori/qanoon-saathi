"""trigram index on section titles

Revision ID: 16a706ee7fc4
Revises: 94777719cba6
Create Date: 2026-10-19 00:55:23.315281

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '16a706ee7fc4'
down_revision: Union[str, Sequence[str], None] = '94777719cba6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
