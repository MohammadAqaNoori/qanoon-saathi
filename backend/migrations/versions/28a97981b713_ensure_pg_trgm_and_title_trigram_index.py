"""ensure pg_trgm and title trigram index

Revision ID: 28a97981b713
Revises: 72877bf97a17
Create Date: 2026-10-25 19:59:27.625274

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '28a97981b713'
down_revision: Union[str, Sequence[str], None] = '72877bf97a17'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Fuzzy title matching in search uses similarity(); needs the extension (creating it requires a privileged role
    # on managed databases, in which case enable pg_trgm once by hand).
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE INDEX IF NOT EXISTS ix_sections_title_trgm ON sections USING gin (title gin_trgm_ops)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_sections_title_trgm")
