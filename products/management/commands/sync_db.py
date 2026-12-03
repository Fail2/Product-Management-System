import csv
from collections import Counter
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, IntegrityError, transaction

from products.models import Product


class Command(BaseCommand):
    help = "Synchronize product CSV data with the database."

    def handle(self, *args, **options):
        csv_path = settings.BASE_DIR / "data" / "scrapy_data.csv"
        created_count = 0
        updated_count = 0
        unchanged_count = 0
        skipped_count = 0
        seen_urls = set()
        try:
            with csv_path.open(mode="r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                headers = reader.fieldnames
                if not headers:
                    raise CommandError("The CSV file has no column headers.")

                duplicate_columns = sorted(
                    name for name, count in Counter(headers).items() if count > 1
                )
                if duplicate_columns:
                    raise CommandError(
                        "The CSV file has duplicate columns: "
                        + ", ".join(duplicate_columns)
                    )

                required_columns = {
                    "title", "price", "availability", "product_url", "image_url",
                    "category",
                }
                missing_columns = required_columns - set(headers)

                if missing_columns:
                    raise CommandError(
                        "The CSV file is missing required columns: "
                        + ", ".join(sorted(missing_columns))
                    )
                for row in reader:
                    try:
                        values = self.prepare_row(row, required_columns)
                        if values["product_url"] in seen_urls:
                            raise ValidationError("Repeated product URL in CSV.")

                        with transaction.atomic():
                            product = Product.objects.filter(
                                product_url=values["product_url"]
                            ).first()
                            is_new = product is None
                            if is_new:
                                product = Product()
                                print(product)
                            changed_fields = [
                                name for name, value in values.items()
                                if getattr(product, name) != value
                            ]
                            for name, value in values.items():
                                setattr(product, name, value)

                            product.full_clean()
                            if is_new:
                                product.save()
                            elif changed_fields:
                                product.save(update_fields=changed_fields)

                        seen_urls.add(product.product_url)
                        if is_new:
                            created_count += 1
                        elif changed_fields:
                            updated_count += 1
                        else:
                            unchanged_count += 1
                    except (ValidationError, IntegrityError) as error:
                        skipped_count += 1
                        messages = (
                            error.messages if isinstance(error, ValidationError)
                            else [f"Database integrity error: {error}"]
                        )
                        self.stderr.write(self.style.WARNING(
                            f"Row ending at line {reader.line_num} skipped: "
                            + "; ".join(messages)
                        ))
                        continue
                    except DatabaseError as error:
                        raise CommandError(
                            f"Database failure at CSV line {reader.line_num}: "
                            f"{error}. Earlier completed rows remain saved."
                        ) from error

        except FileNotFoundError as error:
            raise CommandError(f"CSV file not found: {csv_path}") from error
        except OSError as error:
            raise CommandError(f"Cannot read CSV file {csv_path}: {error}") from error
        except (UnicodeError, csv.Error) as error:
            raise CommandError(f"Cannot parse CSV file {csv_path}: {error}") from error

        self.stdout.write(
            f"CSV synchronization completed: {created_count} created, "
            f"{updated_count} updated, {unchanged_count} unchanged, "
            f"{skipped_count} skipped."
        )

    def prepare_row(self, row, required_columns):
        if None in row:
            raise ValidationError("Row contains extra cells.")
        if any(value is None for value in row.values()):
            raise ValidationError("Row contains missing cells.")

        values = {name: row[name].strip() for name in required_columns}
        missing_values = sorted(
            name for name, value in values.items()
            if name != "category" and not value
        )
        if missing_values:
            raise ValidationError(
                "Missing required values: " + ", ".join(missing_values)
            )

        try:
            price = Decimal(values["price"])
        except InvalidOperation as error:
            raise ValidationError("Price must be a valid decimal number.") from error
        if not price.is_finite():
            raise ValidationError("Price must be finite.")
        values["price"] = price

        availability = values["availability"].lower()
        if availability not in {"true", "false"}:
            raise ValidationError("Availability must be True or False.")
        values["availability"] = availability == "true"
        values["category"] = values["category"] or None

        return values
