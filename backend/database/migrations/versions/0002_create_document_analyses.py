"""Create document analysis history.

Revision ID: 0002_create_document_analyses
Revises: 0001_create_documents
Create Date: 2026-07-19
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_create_document_analyses"
down_revision = "0001_create_documents"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document_analyses",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("document_id", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("model_name", sa.Text(), nullable=False),
        sa.Column("prompt_version", sa.Text()),
        sa.Column("input_text_hash", sa.Text()),
        sa.Column("result_path", sa.Text()),
        sa.Column("result_schema_version", sa.Text()),
        sa.Column("error_message", sa.Text()),
        sa.Column(
            "created_at",
            sa.Text(),
            nullable=False,
            server_default=sa.text("(strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))"),
        ),
        sa.Column("started_at", sa.Text()),
        sa.Column("completed_at", sa.Text()),
        sa.Column(
            "updated_at",
            sa.Text(),
            nullable=False,
            server_default=sa.text("(strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))"),
        ),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="ck_document_analyses_status",
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "idx_document_analyses_document_created_at",
        "document_analyses",
        ["document_id", sa.text("created_at DESC")],
    )
    op.execute(
        "CREATE TRIGGER update_document_analyses_updated_at "
        "AFTER UPDATE ON document_analyses "
        "FOR EACH ROW WHEN NEW.updated_at = OLD.updated_at "
        "BEGIN "
        "UPDATE document_analyses SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') "
        "WHERE id = NEW.id; "
        "END"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS update_document_analyses_updated_at")
    op.drop_index("idx_document_analyses_document_created_at", table_name="document_analyses")
    op.drop_table("document_analyses")
