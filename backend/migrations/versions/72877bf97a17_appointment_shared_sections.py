"""appointment shared sections

Revision ID: 72877bf97a17
Revises: 69bbf78c5d0f
Create Date: 2026-10-21 11:51:40.783231

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '72877bf97a17'
down_revision: Union[str, Sequence[str], None] = '69bbf78c5d0f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("appointments", sa.Column("shared_sections", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False))


def downgrade() -> None:
    op.drop_column("appointments", "shared_sections")
