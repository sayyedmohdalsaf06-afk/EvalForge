"""Store optional reviewer suggestions on comparison results."""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("comparison_results", sa.Column("ai_review", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("comparison_results", "ai_review")
