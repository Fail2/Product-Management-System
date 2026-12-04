# Django Product Management System

A Django application that synchronizes book product data from a Scrapy-generated CSV file into SQLite. Users can browse products, edit their details, and delete individual records through a responsive web interface.

## Features

- Import products dynamically from a CSV file using a custom `sync_db` management command.
- Create new records and update existing records, matching by unique product URL.
- Run synchronization repeatedly without creating duplicates for unchanged URLs.
- Validate CSV records and report created, updated, unchanged, and skipped counts.
- Browse product cards ordered by title and primary key.
- Display product images, titles, prices, availability, categories, and source links.
- Edit all six product fields through a prefilled Django ModelForm.
- Delete a selected product after browser confirmation using a CSRF-protected POST form.
- Display success/error notifications, form validation errors, an empty state, and image fallbacks.

Products are created through CSV synchronization; there is no manual create page.

## Technology used

| Component | Implementation |
|---|---|
| Language | Python 3.12 or newer, as declared in `pyproject.toml` |
| Framework | Django; the current lockfile pins version 6.1.3 |
| Environment and dependencies | uv, `pyproject.toml`, and `uv.lock` |
| Database | SQLite through the Django ORM |
| Templates | Django Template Language and HTML |
| Forms | Django ModelForm, currently defined in `products/models.py` |
| Styling | Tailwind CSS v4 Play CDN, with no Node build step or custom CSS file |
| Browser interactions | JavaScript delete confirmation, notification dismissal, and image fallback |

Tailwind and remote book images require internet access. The Play CDN is intended for development, which matches this assignment's local setup. Prices are displayed without assuming a currency.

## Project structure

```text
.
├── README.md
├── requirements.txt
├── manage.py
├── pyproject.toml
├── uv.lock
├── .gitignore
├── data/
│   └── scrapy_data.csv
├── product_management/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
└── products/
    ├── __init__.py
    ├── admin.py
    ├── apps.py
    ├── models.py
    ├── views.py
    ├── urls.py
    ├── tests.py
    ├── migrations/
    │   ├── __init__.py
    │   ├── 0001_initial.py
    │   └── 0002_alter_product_category.py
    ├── management/
    │   └── commands/
    │       └── sync_db.py
    └── templates/products/
        ├── base.html
        ├── product_list.html
        └── product_form.html
```

SQLite's `db.sqlite3` and the `.venv` directory are generated locally and ignored by Git.

## Installation and setup with uv

### 1. Install uv

Follow the [official uv installation instructions](https://docs.astral.sh/uv/getting-started/installation/) for your operating system. Open a new terminal if needed, then confirm installation:

```bash
uv --version
```

### 2. Open the project directory
```
git clone https://github.com/Fail2/Product-Management-System
cd Product-Management-System
```   

Clone or download this repository, then open a terminal in its root directory—the directory containing `manage.py` and `pyproject.toml`. Run all commands below from there.

### 3. Create the environment and install dependencies

```bash
uv sync --locked --python 3.12
```

This creates the local `.venv` environment and installs dependencies from `uv.lock`. Python 3.12 is the runtime used for the setup instructions; uv can download it when automatic Python downloads are enabled.

There is no need to run `python -m venv` or manually activate the environment: `uv run` executes commands inside the project environment. Dependency installation may require internet access.

### 4. Apply database migrations

```bash
uv run python manage.py migrate
```

This creates the SQLite database and applies the included migrations. A fresh checkout does not need `makemigrations` because the migration files already exist.

After you change a model during development, generate and apply its migration:

```bash
uv run python manage.py makemigrations
uv run python manage.py migrate
```

### 5. Synchronize the CSV dataset

```bash
uv run python manage.py sync_db
```

Review the terminal summary and any skipped-row warnings.

### 6. Start the development server

```bash
uv run python manage.py runserver
```

Open [http://127.0.0.1:8000/products/](http://127.0.0.1:8000/products/).

Stop the server with `Ctrl+C`.

## CSV location and format

The supplied dataset is [data/scrapy_data.csv](data/scrapy_data.csv), containing **35 product records**. The command resolves this path relative to Django's `BASE_DIR`.

Required header:

```csv
title,price,availability,product_url,image_url,category
```

The importer reads UTF-8 CSV, including files with a UTF-8 byte order mark, using Python's `csv.DictReader`.

| Field | Current validation |
|---|---|
| `title` | Required; up to 255 characters |
| `price` | Required finite decimal; at least 0.01; up to 10 total digits and 2 decimal places |
| `availability` | Required CSV text `True` or `False`, case-insensitive; stored as a boolean |
| `product_url` | Required valid URL; up to 500 characters; unique database constraint |
| `image_url` | Required valid URL; up to 500 characters |
| `category` | Required; up to 50 characters |

The importer strips surrounding whitespace. Quote values containing commas according to standard CSV rules. Do not hardcode product records in Python or templates.

Missing or duplicate required headers cause the command to fail. Invalid records and repeated valid product URLs are skipped with line information; the first successfully processed occurrence of a URL wins. Each row is handled in its own database transaction. A fatal database error stops the command, while earlier completed rows remain saved.

## Synchronization strategy

`product_url` identifies the same product across synchronization runs and is protected by a database uniqueness constraint.

- A URL absent from the database creates a new product.
- An existing URL with changed fields updates that product.
- An existing URL with identical values is counted as unchanged.
- Records absent from the CSV are not deleted from the database.

The CSV is authoritative for matching URLs. This has three consequences:

1. A later sync overwrites manual edits with values from the CSV.
2. A deleted product is recreated if its URL remains in the CSV.
3. Editing a product URL changes its sync identity. The next sync may create another product using the original CSV URL, while retaining the manually edited record.

To check repeatability, run the command twice without changing the CSV or database:

```bash
uv run python manage.py sync_db
uv run python manage.py sync_db
```

For a valid dataset already synchronized, the second run should create and update zero records.

## Routes and usage

| URL | Methods | URL name | Functionality |
|---|---|---|---|
| `/products/` | GET | `products:product_list` | List products |
| `/products/<product_id>/update/` | GET, POST | `products:product_update` | Display and submit the edit form |
| `/products/<product_id>/delete/` | POST | `products:product_delete` | Delete the selected product |

Use **Edit** on a card to open its prefilled form. Invalid submissions redisplay the form with errors; a successful submission redirects to the library with a success notification.

Use **Delete** to open the browser confirmation dialog. Cancel leaves the record unchanged. Confirm submits the POST form, deletes the selected record, and redirects to the library.

Missing product IDs currently redirect to the library with an error notification. Unsupported HTTP methods return 405. Forms use normal server rendering and redirects, so submissions reload the page; they do not use a JSON/fetch workflow.


