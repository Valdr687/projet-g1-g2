"""Cascade tokens and memberships on deletion; retire unused legacy group."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

NAMING = {"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"}


def replace_foreign_keys(cascade):
    # SQLite legacy constraints are unnamed; PostgreSQL supplies its own names.
    inspector = sa.inspect(op.get_bind())
    for table in ("refreshtoken", "usergrouplink"):
        constraints = inspector.get_foreign_keys(table)
        with op.batch_alter_table(table, naming_convention=NAMING) as batch:
            for constraint in constraints:
                column = constraint["constrained_columns"][0]
                target = constraint["referred_table"]
                name = constraint["name"] or f"fk_{table}_{column}_{target}"
                batch.drop_constraint(name, type_="foreignkey")
                batch.create_foreign_key(
                    f"fk_{table}_{column}_{target}", target, [column], ["id"],
                    ondelete="CASCADE" if cascade else None,
                )


def upgrade():
    replace_foreign_keys(True)
    op.execute(sa.text('DELETE FROM "group" WHERE name = \'doctor\' '
                       'AND NOT EXISTS (SELECT 1 FROM usergrouplink WHERE group_id = "group".id)'))


def downgrade():
    replace_foreign_keys(False)
    # Do not recreate application-specific groups that an operator may have removed.
