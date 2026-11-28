"""Initial local application schema."""

from alembic import op
from backend.app.db import md

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    md.create_all(op.get_bind())


def downgrade():
    md.drop_all(op.get_bind())
