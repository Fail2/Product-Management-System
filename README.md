# Django Product Management System

A Django book catalog that scrapes [Books to Scrape](https://books.toscrape.com/), exports book details to CSV, and synchronizes the records into SQLite. Users can browse books by category, open detailed product pages, edit core details, and delete individual records.

## Features

- Discover categories and randomly select **20 distinct categories** per scrape.
- Scrape every listing page and each unique book's details within those categories. There is no separate sample of 20 homepage books.
- Deduplicate scraped books by product URL and, when available, UPC.
- Export 14 consistent CSV columns, preserving source prices, stock text, and rating words.
- Import new records, update changed records, and count unchanged/skipped records without duplicating matching product URLs.
- Browse all books or one category, ordered by title and primary key, with **at most 20 books per page**.
- Navigate with Previous and Next controls; the selected category is preserved between pages.
- Use a category sidebar on desktop and a fixed hamburger category menu on smaller screens.
- Open a local details page by clicking a product card. Edit, Delete, and external source links retain their own actions.
- Display star ratings, full descriptions, product information, missing-data fallbacks, and image-error fallbacks. Rating text on listing cards is available to screen readers.
- Edit title, price, availability, product URL, image URL, and category through a prefilled ModelForm.
- Delete a selected product through a CSRF-protected POST form after browser confirmation.

Products are created through CSV synchronization; there is no manual create page. Category navigation is the only browsing selection: price, stock, and rating filters are outside the revised scope. Pagination uses Previous/Next rather than numbered page links.

## Technology used

| Component | Implementation |
|---|---|
| Language | Python 3.12 or newer, as declared in `pyproject.toml` |
| Framework | Django; the current lockfile pins version 6.1.3 |
| Environment and dependencies | uv, `pyproject.toml`, and `uv.lock` |
| Database | SQLite through the Django ORM |
| Scraping | Requests and Beautiful Soup with Python’s built-in HTML parser; lxml is also declared as a dependency |
| Templates | Django Template Language and HTML |
| Forms | Django ModelForm, currently defined in `products/models.py` |
| Styling | Tailwind CSS v4 Play CDN, with no Node build step or custom CSS file |
| Browser interactions | Native details/summary hamburger menu with JavaScript dismissal, delete confirmation, notifications, and image fallback |

Scraping, Tailwind, and remote book images require internet access. Tailwind Play CDN is intended for development. Prices retain their scraped currency symbols, such as `£16.85`.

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
    ├── management/
    │   └── commands/
    │       ├── scrap_books.py
    │       └── sync_db.py
    └── templates/products/
        ├── base.html
        ├── product_list.html
        ├── product_details.html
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

```bash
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

### 5. Obtain and synchronize the CSV dataset

To use the existing committed dataset, skip scraping and run `sync_db` below.

To collect a fresh dataset first:

```bash
uv run python manage.py scrap_books
```

This selects 20 random categories, follows their pagination, and exports their book records to `data/scrapy_data.csv`. The selected categories and resulting book count can vary between runs. A successful export replaces the previous CSV; it does not modify the database.

Then import the CSV:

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

## CSV location, format, and model

Both management commands resolve [data/scrapy_data.csv](data/scrapy_data.csv) relative to Django's `BASE_DIR`. The record count depends on the randomly selected categories; it is not fixed at 35 or 20 books.

All 14 headers are required, even when an optional field value is empty:

```csv
title,price,availability,rating,product_url,image_url,category,description,upc,product_type,price_excl_tax,price_incl_tax,tax,number_of_reviews
```

One `Product` model stores every book; category names are stored directly on products. The sidebar uses an alphabetical query for distinct category names represented in the database.

| Field | Model type / maximum length | May be empty on import? |
|---|---|---|
| `title` | CharField / 255 | No |
| `price` | CharField / 50 | No |
| `availability` | CharField / 255 | No |
| `rating` | CharField / 10 | Yes |
| `product_url` | URLField / 500, unique constraint | No |
| `image_url` | URLField / 500 | No |
| `category` | CharField / 100 | No |
| `description` | TextField | Yes |
| `upc` | CharField / 32 | Yes |
| `product_type` | CharField / 50 | Yes |
| `price_excl_tax` | CharField / 50 | Yes |
| `price_incl_tax` | CharField / 50 | Yes |
| `tax` | CharField / 50 | Yes |
| `number_of_reviews` | CharField / 20 | Yes |

Prices remain text such as `£16.85`; availability remains text such as `In stock (3 available)`; ratings remain `One`, `Two`, `Three`, `Four`, or `Five`. Reviews and tax also retain their source text, including zero values. The importer does not convert these fields to decimals or booleans. Stock badges use a case-insensitive check for the text `in stock`.

The scraper guards missing HTML elements, reports missing required data, uses request timeouts and HTTP status checks, and reports failures through Django `CommandError`. Unicode line/paragraph separators are replaced with spaces during text extraction. Optional missing details use empty values.

CSV is written with UTF-8 encoding, fixed headers, and `newline=''` using `csv.DictWriter`. The importer uses `csv.DictReader`, accepts a UTF-8 byte order mark, strips surrounding whitespace, and validates records through the model, including URL format and maximum lengths.

Missing/duplicate headers cause the import command to fail. Invalid records, malformed row lengths, and repeated valid product URLs are skipped with line information; the first successfully processed occurrence of a URL wins. Each imported row has its own database transaction. A fatal database error stops the command while earlier completed rows remain saved.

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
| `/products/<product_id>/details/` | GET | `products:product_details` | Show book description and complete product information |
| `/products/<product_id>/update/` | GET, POST | `products:product_update` | Display and submit the edit form |
| `/products/<product_id>/delete/` | POST | `products:product_delete` | Delete the selected product |

Category and page selections use GET query parameters. Examples:

```text
/products/?category=Mystery
/products/?category=Mystery&page=2
/products/?page=2
```

Selecting another category resets the page. Invalid nonnumeric page values use page 1; out-of-range page numbers use the last page. Unknown categories show an empty state.

Click a card's image, text, or background to open its local details page. The details page's **Back to library** link returns to page 1 of that book's category. It does not use browser history or preserve the originating page. The external source link opens the original website in a new tab.

Use **Edit** on a card to open its prefilled form. Invalid submissions redisplay the form with errors; a successful submission redirects to the library with a success notification.

Use **Delete** to open the browser confirmation dialog. Cancel leaves the record unchanged. Confirm submits the POST form, deletes the selected record, and redirects to the library.

Missing product IDs currently redirect to the library with an error notification. Unsupported HTTP methods return 405. Forms use normal server rendering and redirects, so submissions reload the page; they do not use a JSON/fetch workflow.