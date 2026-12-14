"""fotos de recepcion y entrega de las ordenes

Revision ID: 3c7e9a1b5d24
Revises: 68a53bb1b75d
Create Date: 2026-12-11 19:05:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3c7e9a1b5d24'
down_revision = '68a53bb1b75d'
branch_labels = None
depends_on = None


def upgrade():
    # Idempotente: una base creada antes con db.create_all() puede tener ya
    # la tabla y no debe romper la actualización.
    from sqlalchemy import inspect
    bind = op.get_bind()
    if 'orden_fotos' in inspect(bind).get_table_names():
        return

    op.create_table('orden_fotos',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('orden_id', sa.Integer(), nullable=False),
    sa.Column('tipo', sa.Text(), nullable=False),
    sa.Column('nombre_archivo', sa.Text(), nullable=False),
    sa.Column('descripcion', sa.Text(), nullable=True),
    sa.Column('fecha_subida', sa.DateTime(), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['orden_id'], ['ordenes.id'],
                            name=op.f('fk_orden_fotos_orden_id_ordenes')),
    sa.ForeignKeyConstraint(['usuario_id'], ['usuarios.id'],
                            name=op.f('fk_orden_fotos_usuario_id_usuarios')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_orden_fotos'))
    )
    with op.batch_alter_table('orden_fotos', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_orden_fotos_orden_id'),
                              ['orden_id'], unique=False)


def downgrade():
    with op.batch_alter_table('orden_fotos', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_orden_fotos_orden_id'))

    op.drop_table('orden_fotos')
