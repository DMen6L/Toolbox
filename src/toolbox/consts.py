from pathlib import Path

from platformdirs import user_config_path, user_data_path

CONFIG_PATH = user_config_path("toolbox", appauthor=False) / "config.toml"
DATABASE_PATH = user_data_path("toolbox", appauthor=False) / "tasks.db"

APP_CSS_PATH = Path(__file__).parent / "toolbox.tcss"
