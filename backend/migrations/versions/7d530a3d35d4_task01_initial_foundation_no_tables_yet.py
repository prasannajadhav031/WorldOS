"""TASK01 initial foundation (no tables yet)

Intentionally empty: TASK 01 wires Alembic/settings/health only. The world
ontology/entity tables (WORLDOS.md §5) are created by TASK 02 migrations, so
this revision only establishes the migration chain head.

Revision ID: 7d530a3d35d4
Revises: 
Create Date: 2026-12-16 12:25:56.927523

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7d530a3d35d4'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
