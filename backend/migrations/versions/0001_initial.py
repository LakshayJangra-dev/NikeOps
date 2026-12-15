"""Initial NikeOps schema"""
from alembic import op
import sqlalchemy as sa
revision="0001_initial"
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("users",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("username",sa.String(),nullable=True),sa.Column("password_hash",sa.String(),nullable=True),sa.Column("role",sa.String(),nullable=True))
    op.create_index("ix_users_username","users",["username"],unique=True)
    op.create_table("products",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("sku",sa.String(),nullable=True),sa.Column("name",sa.String(),nullable=True),sa.Column("category",sa.String(),nullable=True),sa.Column("size",sa.String(),nullable=True),sa.Column("color",sa.String(),nullable=True),sa.Column("price",sa.Float(),nullable=True),sa.Column("stock",sa.Integer(),nullable=True),sa.Column("created_at",sa.DateTime(),nullable=True))
    op.create_index("ix_products_sku","products",["sku"],unique=True)
    op.create_table("sales",sa.Column("id",sa.Integer(),primary_key=True),sa.Column("sku",sa.String(),nullable=True),sa.Column("quantity",sa.Integer(),nullable=True),sa.Column("amount",sa.Float(),nullable=True),sa.Column("sold_at",sa.DateTime(),nullable=True))
def downgrade():
    op.drop_table("sales"); op.drop_index("ix_products_sku",table_name="products"); op.drop_table("products"); op.drop_index("ix_users_username",table_name="users"); op.drop_table("users")
