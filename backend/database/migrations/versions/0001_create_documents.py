"""Create the documents table.

Revision ID: 0001_create_documents
Revises:
Create Date: 2026-07-19
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_create_documents"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.Text(), primary_key=True),
        sa.Column("original_filename", sa.Text(), nullable=False),
        sa.Column("upload_path", sa.Text(), nullable=False),
        sa.Column("content_type", sa.Text()),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.Text()),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("page_count", sa.Integer()),
        sa.Column("extracted_characters", sa.Integer()),
        sa.Column("extracted_images", sa.Integer()),
        sa.Column("extracted_path", sa.Text()),
        sa.Column("result_path", sa.Text()),
        sa.Column("error_message", sa.Text()),
        sa.Column(
            "created_at",
            sa.Text(),
            nullable=False,
            server_default=sa.text("(strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))"),
        ),
        sa.Column(
            "updated_at",
            sa.Text(),
            nullable=False,
            server_default=sa.text("(strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))"),
        ),
        sa.Column("processed_at", sa.Text()),
        sa.CheckConstraint("file_size_bytes >= 0", name="ck_documents_file_size_bytes"),
        sa.CheckConstraint(
            "status IN ('uploaded', 'text_extracted', 'ocr_required', "
            "'information_extracted', 'failed')",
            name="ck_documents_status",
        ),
        sa.CheckConstraint("page_count IS NULL OR page_count >= 0", name="ck_documents_page_count"),
        sa.CheckConstraint(
            "extracted_characters IS NULL OR extracted_characters >= 0",
            name="ck_documents_extracted_characters",
        ),
        sa.CheckConstraint(
            "extracted_images IS NULL OR extracted_images >= 0",
            name="ck_documents_extracted_images",
        ),
    )
    op.create_index(
        "idx_documents_status_created_at", "documents", ["status", sa.text("created_at DESC")]
    )
    op.execute(
        "CREATE INDEX idx_documents_sha256 ON documents (sha256) "
        "WHERE sha256 IS NOT NULL"
    )
    op.execute(
        "CREATE TRIGGER update_documents_updated_at "
        "AFTER UPDATE ON documents "
        "FOR EACH ROW WHEN NEW.updated_at = OLD.updated_at "
        "BEGIN "
        "UPDATE documents SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now') "
        "WHERE id = NEW.id; "
        "END"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS update_documents_updated_at")
    op.drop_index("idx_documents_sha256", table_name="documents")
    op.drop_index("idx_documents_status_created_at", table_name="documents")
    op.drop_table("documents")
