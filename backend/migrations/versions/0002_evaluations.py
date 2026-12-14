"""Add versioned datasets and paired evaluation results."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("datasets", sa.Column("id", sa.String(36), primary_key=True), sa.Column("name", sa.String(255), nullable=False), sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.id"), nullable=False), sa.Column("cases", sa.JSON, nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_table("comparisons", sa.Column("id", sa.String(36), primary_key=True), sa.Column("dataset_id", sa.String(36), sa.ForeignKey("datasets.id"), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("status", sa.String(20), nullable=False), sa.Column("config", sa.JSON, nullable=False))
    op.create_table("comparison_results", sa.Column("id", sa.String(36), primary_key=True), sa.Column("comparison_id", sa.String(36), sa.ForeignKey("comparisons.id"), nullable=False), sa.Column("case_id", sa.String(100), nullable=False), sa.Column("variant", sa.String(1), nullable=False), sa.Column("status", sa.String(20), nullable=False), sa.Column("evidence", sa.JSON, nullable=False), sa.Column("messages", sa.JSON, nullable=False), sa.Column("answer", sa.Text), sa.Column("error", sa.Text), sa.Column("retrieval_ms", sa.Float, nullable=False), sa.Column("model_ms", sa.Float, nullable=False), sa.Column("input_tokens", sa.Integer), sa.Column("output_tokens", sa.Integer), sa.Column("review", sa.JSON), sa.UniqueConstraint("comparison_id", "case_id", "variant", name="unique_comparison_case_variant"))
    op.create_index("ix_comparison_results_comparison_id", "comparison_results", ["comparison_id"])


def downgrade():
    op.drop_index("ix_comparison_results_comparison_id", table_name="comparison_results")
    op.drop_table("comparison_results")
    op.drop_table("comparisons")
    op.drop_table("datasets")
