from alembic import op
import sqlalchemy as sa


revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "page_views",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("path", sa.String(length=220), nullable=False),
        sa.Column("referrer_host", sa.String(length=253), nullable=False),
        sa.Column("views", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("day", "path", "referrer_host", name=op.f("pk_page_views")),
    )


def downgrade() -> None:
    op.drop_table("page_views")
