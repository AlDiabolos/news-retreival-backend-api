"""drop users and posts, add articles

Revision ID: 695ebb33768c
Revises: 8d5255445446
Create Date: 2026-04-27 20:11:55.279313

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '695ebb33768c'
down_revision: Union[str, Sequence[str], None] = '8d5255445446'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
