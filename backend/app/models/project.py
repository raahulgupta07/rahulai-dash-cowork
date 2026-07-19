"""Project — a lightweight user-created folder for the Work (cowork) surface (Phase 5).

A Project is just a name + notes + a set of uploaded files. In Work mode the
picker lets a user pick a Project (or create one); a Work task scoped to a
project can read its files, and files the task produces land in the project
folder. Gated behind ``flags.PROJECTS`` at read time (routes 404/empty when
OFF). Kept deliberately minimal — no schema change to reports; a report's
project binding lives in ``report.config['project_id']`` (JSON column).
"""
from sqlalchemy import Column, String, ForeignKey
from .base import BaseSchema


class Project(BaseSchema):
    __tablename__ = "projects"

    organization_id = Column(String(36), ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    notes = Column(String, nullable=True)
    created_by = Column(String(36), ForeignKey("users.id"), nullable=True)
