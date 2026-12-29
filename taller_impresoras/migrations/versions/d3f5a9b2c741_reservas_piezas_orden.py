"""solicitudes y reservas de piezas vinculadas a órdenes"""
from alembic import op
import sqlalchemy as sa

revision = 'd3f5a9b2c741'
down_revision = 'c8d4a1f2b690'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'reservas_piezas',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('orden_id', sa.Integer(), sa.ForeignKey('ordenes.id'), nullable=False),
        sa.Column('pieza_id', sa.Integer(), sa.ForeignKey('piezas.id'), nullable=False),
        sa.Column('cantidad', sa.Float(), nullable=False),
        sa.Column('estado', sa.Text(), nullable=False, server_default='solicitada'),
        sa.Column('observacion', sa.Text()),
        sa.Column('solicitado_en', sa.DateTime(), nullable=False),
        sa.Column('solicitado_por_id', sa.Integer(), sa.ForeignKey('usuarios.id')),
        sa.Column('reservado_en', sa.DateTime()),
        sa.Column('consumido_en', sa.DateTime()),
        sa.Column('liberado_en', sa.DateTime()),
        sa.Column('actualizado_por_id', sa.Integer(), sa.ForeignKey('usuarios.id')),
    )
    op.create_index('ix_reservas_piezas_orden_id', 'reservas_piezas', ['orden_id'])
    op.create_index('ix_reservas_piezas_pieza_id', 'reservas_piezas', ['pieza_id'])
    op.create_index('ix_reservas_piezas_estado', 'reservas_piezas', ['estado'])
    op.create_index('ix_reservas_piezas_solicitado_en', 'reservas_piezas', ['solicitado_en'])


def downgrade():
    op.drop_table('reservas_piezas')
