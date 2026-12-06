"""ćwiczenia bez obciążenia: exercise.uses_weight, exercise_set.weight_kg nullable"""
import sqlalchemy as sa
from alembic import op

revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('exercise') as b:
        b.add_column(sa.Column('uses_weight', sa.Boolean, nullable=False, server_default=sa.true()))
    with op.batch_alter_table('exercise_set') as b:
        b.drop_constraint('ck_set_weight_pos', type_='check')
        b.alter_column('weight_kg', existing_type=sa.Numeric(6, 2), nullable=True)
        b.create_check_constraint('ck_set_weight_pos', 'weight_kg IS NULL OR weight_kg > 0')


def downgrade():
    op.execute('UPDATE exercise_set SET weight_kg = 1 WHERE weight_kg IS NULL')
    with op.batch_alter_table('exercise_set') as b:
        b.drop_constraint('ck_set_weight_pos', type_='check')
        b.alter_column('weight_kg', existing_type=sa.Numeric(6, 2), nullable=False)
        b.create_check_constraint('ck_set_weight_pos', 'weight_kg > 0')
    with op.batch_alter_table('exercise') as b:
        b.drop_column('uses_weight')
