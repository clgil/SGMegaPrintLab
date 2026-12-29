"""presupuestos versionados y evidencia de aprobación del cliente

Revision ID: 9a2f7c1d4e60
Revises: 3c7e9a1b5d24
Create Date: 2026-12-29
"""
from alembic import op
import sqlalchemy as sa

revision = '9a2f7c1d4e60'
down_revision = '3c7e9a1b5d24'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'presupuestos' not in inspector.get_table_names():
        op.create_table(
            'presupuestos',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('orden_id', sa.Integer(), sa.ForeignKey('ordenes.id'), nullable=False),
            sa.Column('version', sa.Integer(), nullable=False),
            sa.Column('estado', sa.Text(), nullable=False, server_default='pendiente'),
            sa.Column('moneda', sa.Text(), nullable=False, server_default='CUP'),
            sa.Column('subtotal', sa.Numeric(12, 2), nullable=False, server_default='0'),
            sa.Column('descuento', sa.Numeric(12, 2), nullable=False, server_default='0'),
            sa.Column('impuesto_porcentaje', sa.Numeric(5, 2), nullable=False, server_default='0'),
            sa.Column('impuesto_monto', sa.Numeric(12, 2), nullable=False, server_default='0'),
            sa.Column('total', sa.Numeric(12, 2), nullable=False, server_default='0'),
            sa.Column('validez_hasta', sa.Date()),
            sa.Column('observaciones', sa.Text()),
            sa.Column('creado_en', sa.DateTime(), nullable=False),
            sa.Column('creado_por_id', sa.Integer(), sa.ForeignKey('usuarios.id')),
            sa.Column('respondido_en', sa.DateTime()),
            sa.Column('nombre_quien_responde', sa.Text()),
            sa.Column('metodo_respuesta', sa.Text()),
            sa.Column('evidencia_respuesta', sa.Text()),
            sa.UniqueConstraint('orden_id', 'version', name='uq_presupuesto_orden_version'),
        )
        op.create_index('ix_presupuestos_orden_id', 'presupuestos', ['orden_id'])
        op.create_index('ix_presupuestos_estado', 'presupuestos', ['estado'])
    if 'presupuesto_items' not in inspector.get_table_names():
        op.create_table(
            'presupuesto_items',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('presupuesto_id', sa.Integer(), sa.ForeignKey('presupuestos.id'), nullable=False),
            sa.Column('tipo', sa.Text(), nullable=False, server_default='servicio'),
            sa.Column('descripcion', sa.Text(), nullable=False),
            sa.Column('cantidad', sa.Numeric(12, 3), nullable=False, server_default='1'),
            sa.Column('precio_unitario', sa.Numeric(12, 2), nullable=False, server_default='0'),
            sa.Column('importe', sa.Numeric(12, 2), nullable=False, server_default='0'),
        )
        op.create_index('ix_presupuesto_items_presupuesto_id', 'presupuesto_items', ['presupuesto_id'])


def downgrade():
    op.drop_table('presupuesto_items')
    op.drop_table('presupuestos')
