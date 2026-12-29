"""more law categories

Revision ID: 69bbf78c5d0f
Revises: 16a706ee7fc4
Create Date: 2026-10-19 20:52:05.481779

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '69bbf78c5d0f'
down_revision: Union[str, Sequence[str], None] = '16a706ee7fc4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("ck_acts_category", "acts", type_="check")
    op.create_check_constraint("ck_acts_category", "acts", "category in ('constitutional','criminal','civil','family','property','labour','cyber','consumer','commercial','evidence','tax','corporate','immigration','intellectual')")


def downgrade() -> None:
    op.drop_constraint("ck_acts_category", "acts", type_="check")
    op.create_check_constraint("ck_acts_category", "acts", "category in ('constitutional','criminal','civil','family','property','labour','cyber','consumer','commercial','evidence')")
