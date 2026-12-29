"""establece CUP como moneda predeterminada de nuevos presupuestos

Revision ID: a7c4e92b1f60
Revises: 9a2f7c1d4e60
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = 'a7c4e92b1f60'
down_revision = '9a2f7c1d4e60'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('presupuestos') as batch_op:
        batch_op.alter_column('moneda', existing_type=sa.Text(),
                              existing_nullable=False, server_default='CUP')


def downgrade():
    with op.batch_alter_table('presupuestos') as batch_op:
        batch_op.alter_column('moneda', existing_type=sa.Text(),
                              existing_nullable=False, server_default='USD')
