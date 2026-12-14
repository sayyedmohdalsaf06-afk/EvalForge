"""Create the first immutable schema revision."""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table("documents", sa.Column("id", sa.String(36), primary_key=True), sa.Column("filename", sa.String(255), nullable=False), sa.Column("sha256", sa.String(64), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("embedding_model", sa.String(255), nullable=False), sa.Column("chunk_size", sa.Integer, nullable=False), sa.Column("overlap", sa.Integer, nullable=False))
    op.create_table("passages", sa.Column("id", sa.String(36), primary_key=True), sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.id"), nullable=False), sa.Column("section", sa.String(255), nullable=False), sa.Column("start_offset", sa.Integer, nullable=False), sa.Column("end_offset", sa.Integer, nullable=False), sa.Column("text", sa.Text, nullable=False), sa.Column("embedding", Vector(384), nullable=False))
    op.create_index("ix_passages_document_id", "passages", ["document_id"])
    op.create_table("attempts", sa.Column("id", sa.String(36), primary_key=True), sa.Column("document_id", sa.String(36), sa.ForeignKey("documents.id"), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("question", sa.Text, nullable=False), sa.Column("status", sa.String(20), nullable=False), sa.Column("provider", sa.String(20), nullable=False), sa.Column("model", sa.String(255), nullable=False), sa.Column("prompt_version", sa.String(30), nullable=False), sa.Column("settings", sa.JSON, nullable=False), sa.Column("evidence", sa.JSON, nullable=False), sa.Column("messages", sa.JSON, nullable=False), sa.Column("answer", sa.Text), sa.Column("error", sa.Text), sa.Column("retrieval_ms", sa.Float, nullable=False), sa.Column("model_ms", sa.Float), sa.Column("total_ms", sa.Float, nullable=False), sa.Column("input_tokens", sa.Integer), sa.Column("output_tokens", sa.Integer))


def downgrade():
    op.drop_table("attempts")
    op.drop_index("ix_passages_document_id", table_name="passages")
    op.drop_table("passages")
    op.drop_table("documents")
