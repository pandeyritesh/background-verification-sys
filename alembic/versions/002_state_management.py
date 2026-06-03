"""Add state management columns.

Revision ID: 002_state_management
Revises: 001_initial
Create Date: 2026-06-03 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "002_state_management"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("verification_requests", sa.Column("data_hash", sa.String(length=64), nullable=True))
    op.add_column("verification_executions", sa.Column("dependencies", JSONB, nullable=True, server_default="[]"))


def downgrade() -> None:
    op.drop_column("verification_executions", "dependencies")
    op.drop_column("verification_requests", "data_hash")
