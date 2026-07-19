from sqlalchemy import Column, String, JSON, ForeignKey, Index
from sqlalchemy.orm import relationship

from app.models.base import BaseSchema


class MetricsView(BaseSchema):
    """A declarative metrics-view Explore dashboard model (HYBRID_METRICS_VIEW).

    A named, org-scoped bundle of measures + dimensions (+ an optional time
    dimension) stored as a `config` spec. Rendered by the native Explore
    surface (KPI rail + dimension leaderboards). Additive — does not touch
    dash core. One row per (organization, name).
    """
    __tablename__ = "metrics_views"
    __table_args__ = (
        Index('ix_metrics_view_org_name', 'organization_id', 'name'),
    )

    name = Column(String, nullable=False)
    organization_id = Column(String(36), ForeignKey('organizations.id'), nullable=False, index=True)
    data_source_id = Column(String(36), ForeignKey('data_sources.id'), nullable=True, index=True)

    # {"measures":[...], "dimensions":[{"table":..,"column":..}],
    #  "time_dim":{"table":..,"column":..}, "default_compare":"previous_period"}
    config = Column(JSON, nullable=True)
    status = Column(String, nullable=False, default='active')

    # Relationships
    organization = relationship("Organization")
    data_source = relationship("DataSource")
