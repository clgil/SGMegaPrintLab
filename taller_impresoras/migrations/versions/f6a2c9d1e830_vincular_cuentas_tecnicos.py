"""vincular cuentas de usuario con fichas de técnico"""
from alembic import op
import sqlalchemy as sa

revision = 'f6a2c9d1e830'
down_revision = 'e4b7c2d91a60'
branch_labels = None
depends_on = None


def upgrade():
    # SQLite permite añadir la columna nullable sin reconstruir usuarios.
    # La ruta administrativa valida que el ID corresponda a un técnico activo.
    op.add_column('usuarios', sa.Column('tecnico_id', sa.Integer(), nullable=True))
    op.create_index('ix_usuarios_tecnico_id', 'usuarios', ['tecnico_id'])


def downgrade():
    op.drop_index('ix_usuarios_tecnico_id', table_name='usuarios')
    op.drop_column('usuarios', 'tecnico_id')
