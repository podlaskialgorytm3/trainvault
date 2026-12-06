"""schemat początkowy"""
import sqlalchemy as sa
from alembic import op

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('user',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('username', sa.String(50), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=False))
    tt = op.create_table('training_type',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(50), nullable=False, unique=True))
    op.bulk_insert(tt, [{'name': 'Bieg'}, {'name': 'Siłowy'}])
    op.create_table('training',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('training_type_id', sa.Integer, sa.ForeignKey('training_type.id'), nullable=False),
        sa.Column('training_date', sa.Date, nullable=False, index=True),
        sa.Column('notes', sa.Text))
    op.create_table('running_details',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('training_id', sa.Integer, sa.ForeignKey('training.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('distance_km', sa.Numeric(6, 2), nullable=False),
        sa.Column('pace', sa.String(10), nullable=False),
        sa.Column('average_heart_rate', sa.Integer),
        sa.Column('run_description', sa.String(255)),
        sa.CheckConstraint('distance_km > 0', name='ck_run_distance_pos'))
    op.create_table('exercise',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('muscle_group', sa.String(50)),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('user.id', ondelete='CASCADE'), index=True),
        sa.UniqueConstraint('user_id', 'name', name='uq_exercise_user_name'))
    op.create_table('training_exercise',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('training_id', sa.Integer, sa.ForeignKey('training.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('exercise_id', sa.Integer, sa.ForeignKey('exercise.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('order_no', sa.Integer, nullable=False))
    op.create_table('exercise_set',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('training_exercise_id', sa.Integer, sa.ForeignKey('training_exercise.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('set_number', sa.Integer, nullable=False),
        sa.Column('repetitions', sa.Integer, nullable=False),
        sa.Column('weight_kg', sa.Numeric(6, 2), nullable=False),
        sa.CheckConstraint('repetitions > 0', name='ck_set_reps_pos'),
        sa.CheckConstraint('weight_kg > 0', name='ck_set_weight_pos'))


def downgrade():
    for t in ['exercise_set', 'training_exercise', 'exercise', 'running_details', 'training', 'training_type', 'user']:
        op.drop_table(t)
