from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.base import Base

# Import each module's models here so autogenerate can see its tables, e.g.:
# from app.modules.orders import models as orders_models  # noqa: F401

settings = get_settings()
url = context.config.get_main_option("sqlalchemy.url") or settings.database_url
options = {
    "target_metadata": Base.metadata,
    # SQLite can't ALTER most things in place; batch mode recreates the table instead.
    "render_as_batch": url.startswith("sqlite"),
}

configure_logging(settings.log_level)

if context.is_offline_mode():
    context.configure(url=url, literal_binds=True, **options)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url)
    with engine.connect() as connection:
        context.configure(connection=connection, **options)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
