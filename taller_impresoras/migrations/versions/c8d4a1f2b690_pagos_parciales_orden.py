"""registro de pagos parciales por orden, moneda y presupuesto"""
from alembic import op
import sqlalchemy as sa

revision = 'c8d4a1f2b690'
down_revision = 'a7c4e92b1f60'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'pagos_orden',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('orden_id', sa.Integer(), sa.ForeignKey('ordenes.id'), nullable=False),
        sa.Column('presupuesto_id', sa.Integer(), sa.ForeignKey('presupuestos.id')),
        sa.Column('monto', sa.Numeric(12, 2), nullable=False),
        sa.Column('moneda', sa.Text(), nullable=False),
        sa.Column('metodo', sa.Text(), nullable=False),
        sa.Column('referencia', sa.Text()),
        sa.Column('recibido_en', sa.DateTime(), nullable=False),
        sa.Column('recibido_por_id', sa.Integer(), sa.ForeignKey('usuarios.id')),
        sa.Column('estado', sa.Text(), nullable=False, server_default='activo'),
        sa.Column('anulado_en', sa.DateTime()),
        sa.Column('anulado_por_id', sa.Integer(), sa.ForeignKey('usuarios.id')),
        sa.Column('motivo_anulacion', sa.Text()),
    )
    op.create_index('ix_pagos_orden_orden_id', 'pagos_orden', ['orden_id'])
    op.create_index('ix_pagos_orden_presupuesto_id', 'pagos_orden', ['presupuesto_id'])
    op.create_index('ix_pagos_orden_recibido_en', 'pagos_orden', ['recibido_en'])
    op.create_index('ix_pagos_orden_estado', 'pagos_orden', ['estado'])


def downgrade():
    op.drop_table('pagos_orden')
