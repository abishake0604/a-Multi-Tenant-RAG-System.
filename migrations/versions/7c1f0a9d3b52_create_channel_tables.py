"""create channel tables

Revision ID: 7c1f0a9d3b52
Revises: 2205933eec20
Create Date: 2026-12-26 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c1f0a9d3b52'
down_revision: Union[str, Sequence[str], None] = '2205933eec20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('channel_accounts',
    sa.Column('channel', sa.String(length=20), nullable=False),
    sa.Column('account_id', sa.String(length=64), nullable=False),
    sa.Column('company_id', sa.String(length=40), nullable=False),
    sa.Column('display_name', sa.String(length=100), nullable=False),
    sa.Column('access_token', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('updated_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.company_id'], ),
    sa.PrimaryKeyConstraint('channel', 'account_id')
    )
    op.create_index(op.f('ix_channel_accounts_company_id'), 'channel_accounts', ['company_id'], unique=False)
    op.create_table('received_messages',
    sa.Column('message_hash', sa.String(length=64), nullable=False),
    sa.Column('received_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('message_hash')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('received_messages')
    # MySQL needs the index for the foreign key, so it goes with the table.
    op.drop_table('channel_accounts')
