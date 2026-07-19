"""Association table linking a Project to its pinned Data Sources (plan P4).

Mirrors ``project_file_association`` — a plain link table. A folder pins the
data sources it works with; a task run from the folder that names no source
binds to these pins automatically (see ``routes/tasks.py::_auto_pick_sources``).
"""
from sqlalchemy import Table, Column, String, ForeignKey
from .base import BaseSchema

project_data_source_association = Table(
    'project_data_sources',
    BaseSchema.metadata,
    Column('project_id', String(36), ForeignKey('projects.id')),
    Column('data_source_id', String(36), ForeignKey('data_sources.id')),
)
