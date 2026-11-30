"""add test_report column to tasks

Revision ID: b7e2c4a91d3f
Revises: 16f1d4f48cec
Create Date: 2026-11-30 10:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e2c4a91d3f'
down_revision: Union[str, Sequence[str], None] = '16f1d4f48cec'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('tasks', sa.Column('test_report', sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('tasks', 'test_report')
