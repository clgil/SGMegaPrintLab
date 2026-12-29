"""datos de solicitudes de registro de clientes"""
from alembic import op
import sqlalchemy as sa

revision = 'e4b7c2d91a60'
down_revision = 'd3f5a9b2c741'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('usuarios', sa.Column('solicitud_nombre', sa.Text(), nullable=True))
    op.add_column('usuarios', sa.Column('solicitud_telefono', sa.Text(), nullable=True))
    op.add_column('usuarios', sa.Column('solicitud_direccion', sa.Text(), nullable=True))
    op.add_column('usuarios', sa.Column('solicitud_tipo_cliente', sa.Text(), nullable=True))


def downgrade():
    op.drop_column('usuarios', 'solicitud_tipo_cliente')
    op.drop_column('usuarios', 'solicitud_direccion')
    op.drop_column('usuarios', 'solicitud_telefono')
    op.drop_column('usuarios', 'solicitud_nombre')
