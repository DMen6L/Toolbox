# Toolbox

## v0.1.1

First compilable and globally usable version

### Backend

- *main.py* holds the main app logic
- *database.py* holds engine creation currently for sqlite3
- *models.py* holds Task model and it's structure
- *consts.py* holds constant values
- *screens.py* holds screens for now only task adding screen

### Styling

- *toolbox.tcss* holds the main textual app styling

## How to compile

Need:
- uv

Run:
```bash
uv tool install --editable . --python 3.15
uv tool update-shell # if the app is not in your path
```
```
```
