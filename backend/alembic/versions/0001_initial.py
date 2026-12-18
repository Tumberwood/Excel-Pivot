"""initial schema

Revision ID: 0001_initial
Revises: 
Create Date: 2026-12-18
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '0001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('name', sa.String(length=255), nullable=True),
        sa.Column('password_hash', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('email', name='uq_users_email'),
    )

    op.create_table(
        'upload_sessions',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('user_id', sa.String(length=36), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('session_token', sa.String(length=64), nullable=False),
        sa.Column('original_filename', sa.String(length=255), nullable=False),
        sa.Column('stored_filename', sa.String(length=255), nullable=False),
        sa.Column('file_path', sa.String(length=500), nullable=False),
        sa.Column('file_size', sa.BigInteger(), nullable=False),
        sa.Column('file_type', sa.String(length=20), nullable=False),
        sa.Column('sheet_names', sa.JSON(), nullable=True),
        sa.Column('selected_sheet', sa.String(length=255), nullable=True),
        sa.Column('column_metadata', sa.JSON(), nullable=True),
        sa.Column('row_count', sa.Integer(), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.UniqueConstraint('session_token', name='uq_upload_sessions_token'),
    )
    op.create_index('ix_upload_sessions_user_id', 'upload_sessions', ['user_id'])
    op.create_index('ix_upload_sessions_session_token', 'upload_sessions', ['session_token'])
    op.create_index('ix_upload_sessions_expires_at', 'upload_sessions', ['expires_at'])
    op.create_index('ix_upload_sessions_status_created', 'upload_sessions', ['status', 'created_at'])

    op.create_table(
        'pivot_reports',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('upload_session_id', sa.String(length=36), sa.ForeignKey('upload_sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('pivot_config', sa.JSON(), nullable=False),
        sa.Column('options', sa.JSON(), nullable=True),
        sa.Column('last_result_meta', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_pivot_reports_upload_session_id', 'pivot_reports', ['upload_session_id'])

    op.create_table(
        'pivot_report_history',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('report_id', sa.String(length=36), sa.ForeignKey('pivot_reports.id', ondelete='CASCADE'), nullable=False),
        sa.Column('pivot_config', sa.JSON(), nullable=False),
        sa.Column('options', sa.JSON(), nullable=True),
        sa.Column('note', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_pivot_report_history_report_id', 'pivot_report_history', ['report_id'])
    op.create_index('ix_pivot_report_history_created_at', 'pivot_report_history', ['created_at'])


def downgrade() -> None:
    op.drop_index('ix_pivot_report_history_created_at', table_name='pivot_report_history')
    op.drop_index('ix_pivot_report_history_report_id', table_name='pivot_report_history')
    op.drop_table('pivot_report_history')
    op.drop_index('ix_pivot_reports_upload_session_id', table_name='pivot_reports')
    op.drop_table('pivot_reports')
    op.drop_index('ix_upload_sessions_status_created', table_name='upload_sessions')
    op.drop_index('ix_upload_sessions_expires_at', table_name='upload_sessions')
    op.drop_index('ix_upload_sessions_session_token', table_name='upload_sessions')
    op.drop_index('ix_upload_sessions_user_id', table_name='upload_sessions')
    op.drop_table('upload_sessions')
    op.drop_table('users')
