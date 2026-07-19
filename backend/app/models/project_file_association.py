"""Association table linking a Project to its attached uploaded Files (Phase 5).

Mirrors ``report_file_association`` — a plain link table, no extra columns
needed. ``FileReference`` was considered but is report-scoped (non-nullable
``report_id``), not a generic target, so a dedicated table is the
least-invasive option.
"""
from sqlalchemy import Table, Column, String, ForeignKey
from .base import BaseSchema

project_file_association = Table(
    'project_files',
    BaseSchema.metadata,
    Column('project_id', String(36), ForeignKey('projects.id')),
    Column('file_id', String(36), ForeignKey('files.id')),
)
