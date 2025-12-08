"""Initial schema with all tables.

Revision ID: 001_initial
Revises:
Create Date: 2025-01-01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum types (using DO block for IF NOT EXISTS on older PostgreSQL)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE quickbooks_type_enum AS ENUM ('qbo', 'desktop', 'none');
        EXCEPTION WHEN duplicate_object THEN NULL; END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE user_role_enum AS ENUM ('admin', 'reviewer', 'viewer');
        EXCEPTION WHEN duplicate_object THEN NULL; END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE job_status_enum AS ENUM ('uploaded', 'processing', 'extracted', 'validated', 'needs_review', 'ready_to_sync', 'synced', 'failed');
        EXCEPTION WHEN duplicate_object THEN NULL; END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE review_status_enum AS ENUM ('not_required', 'pending', 'approved', 'rejected');
        EXCEPTION WHEN duplicate_object THEN NULL; END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE target_system_enum AS ENUM ('quickbooks_online', 'quickbooks_desktop');
        EXCEPTION WHEN duplicate_object THEN NULL; END $$;
    """)
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE sync_status_enum AS ENUM ('pending', 'success', 'failed');
        EXCEPTION WHEN duplicate_object THEN NULL; END $$;
    """)

    # clients table
    op.create_table(
        'clients',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), unique=True, nullable=False),
        sa.Column('quickbooks_type', postgresql.ENUM('qbo', 'desktop', 'none', name='quickbooks_type_enum', create_type=False), nullable=False, server_default='none'),
        sa.Column('quickbooks_company_id', sa.String(255), nullable=True),
        sa.Column('config_json', postgresql.JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # client_settings table
    op.create_table(
        'client_settings',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), unique=True, nullable=False),
        sa.Column('settings_json', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('clients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('email', sa.String(255), unique=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('role', postgresql.ENUM('admin', 'reviewer', 'viewer', name='user_role_enum', create_type=False), nullable=False, server_default='viewer'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # vendors table
    op.create_table(
        'vendors',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('clients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('normalized_name', sa.String(255), nullable=False),
        sa.Column('quickbooks_vendor_ref_json', postgresql.JSONB, nullable=True),
        sa.Column('default_account_ref_json', postgresql.JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # vendor_aliases table
    op.create_table(
        'vendor_aliases',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('vendor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('vendors.id', ondelete='CASCADE'), nullable=False),
        sa.Column('alias_name', sa.String(255), nullable=False),
        sa.Column('normalized_alias_name', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # jobs table
    op.create_table(
        'jobs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('clients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('status', postgresql.ENUM('uploaded', 'processing', 'extracted', 'validated', 'needs_review', 'ready_to_sync', 'synced', 'failed', name='job_status_enum', create_type=False), nullable=False, server_default='uploaded'),
        sa.Column('source_filename', sa.String(512), nullable=False),
        sa.Column('page_count', sa.Integer, nullable=True),
        sa.Column('error_code', sa.String(100), nullable=True),
        sa.Column('error_details', sa.Text, nullable=True),
        sa.Column('created_by_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_jobs_client_status', 'jobs', ['client_id', 'status'])

    # documents table
    op.create_table(
        'documents',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('storage_path', sa.String(1024), nullable=False),
        sa.Column('mime_type', sa.String(100), nullable=False),
        sa.Column('is_primary', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # pages table
    op.create_table(
        'pages',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('documents.id', ondelete='CASCADE'), nullable=False),
        sa.Column('page_number', sa.Integer, nullable=False),
        sa.Column('image_path', sa.String(1024), nullable=False),
        sa.Column('text_raw', sa.Text, nullable=True),
        sa.Column('layout_json', postgresql.JSONB, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # extraction_results table
    op.create_table(
        'extraction_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('model_name', sa.String(100), nullable=False),
        sa.Column('version', sa.String(50), nullable=False, server_default='1.0'),
        sa.Column('payload_json', postgresql.JSONB, nullable=False),
        sa.Column('tokens_used_prompt', sa.Integer, nullable=True),
        sa.Column('tokens_used_completion', sa.Integer, nullable=True),
        sa.Column('api_latency_ms', sa.Integer, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.UniqueConstraint('job_id', 'model_name', name='uq_extraction_job_model'),
    )

    # merged_invoices table
    op.create_table(
        'merged_invoices',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('job_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('jobs.id', ondelete='CASCADE'), unique=True, nullable=False),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('clients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('vendor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('vendors.id', ondelete='SET NULL'), nullable=True),
        sa.Column('canonical_json', postgresql.JSONB, nullable=False),
        sa.Column('field_confidence_json', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('has_conflicts', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('requires_review', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('review_status', postgresql.ENUM('not_required', 'pending', 'approved', 'rejected', name='review_status_enum', create_type=False), nullable=False, server_default='not_required'),
        sa.Column('reviewed_by_user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # validation_issues table
    op.create_table(
        'validation_issues',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('merged_invoice_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('merged_invoices.id', ondelete='CASCADE'), nullable=False),
        sa.Column('issue_code', sa.String(100), nullable=False),
        sa.Column('field_path', sa.String(255), nullable=True),
        sa.Column('details', sa.Text, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # sync_records table
    op.create_table(
        'sync_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('merged_invoice_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('merged_invoices.id', ondelete='CASCADE'), unique=True, nullable=False),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('clients.id', ondelete='CASCADE'), nullable=False),
        sa.Column('target_system', postgresql.ENUM('quickbooks_online', 'quickbooks_desktop', name='target_system_enum', create_type=False), nullable=False),
        sa.Column('status', postgresql.ENUM('pending', 'success', 'failed', name='sync_status_enum', create_type=False), nullable=False, server_default='pending'),
        sa.Column('request_payload_json', postgresql.JSONB, nullable=False),
        sa.Column('response_payload_json', postgresql.JSONB, nullable=True),
        sa.Column('target_txn_id', sa.String(255), nullable=True),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('sync_records')
    op.drop_table('validation_issues')
    op.drop_table('merged_invoices')
    op.drop_table('extraction_results')
    op.drop_table('pages')
    op.drop_table('documents')
    op.drop_table('jobs')
    op.drop_table('vendor_aliases')
    op.drop_table('vendors')
    op.drop_table('users')
    op.drop_table('client_settings')
    op.drop_table('clients')

    op.execute("DROP TYPE sync_status_enum")
    op.execute("DROP TYPE target_system_enum")
    op.execute("DROP TYPE review_status_enum")
    op.execute("DROP TYPE job_status_enum")
    op.execute("DROP TYPE user_role_enum")
    op.execute("DROP TYPE quickbooks_type_enum")
