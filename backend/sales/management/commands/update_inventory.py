"""
Django Management Command: Update Inventory Levels

This command updates all product inventory levels to ensure each product
has at least the specified minimum stock level, with optional randomization.

Usage:
    python manage.py update_inventory [--min-stock=8] [--max-stock=20] [--randomize] [--dry-run]
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
from sales.models import Product, Inventory
from datetime import datetime
import random


class Command(BaseCommand):
    help = 'Update inventory levels for all products to ensure minimum stock'

    def add_arguments(self, parser):
        parser.add_argument(
            '--min-stock',
            type=int,
            default=8,
            help='Minimum stock level to ensure for all products (default: 8)'
        )

        parser.add_argument(
            '--max-stock',
            type=int,
            default=20,
            help='Maximum stock level when using randomize (default: 20)'
        )

        parser.add_argument(
            '--randomize',
            action='store_true',
            help='Set random stock levels between min-stock and max-stock for all products'
        )

        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be changed without making actual changes'
        )

    def handle(self, *args, **options):
        min_stock = options['min_stock']
        max_stock = options['max_stock']
        randomize = options['randomize']
        dry_run = options['dry_run']

        # Validate arguments
        if max_stock < min_stock:
            raise CommandError(f"max-stock ({max_stock}) cannot be less than min-stock ({min_stock})")
        
        # Initialize statistics
        stats = {
            'total_products': 0,
            'inventory_created': 0,
            'inventory_updated': 0,
            'no_changes_needed': 0,
            'errors': 0
        }

        # Print header
        self.stdout.write("=" * 60)
        self.stdout.write(
            self.style.SUCCESS("🏪 SMART SALES INVENTORY UPDATE")
        )
        self.stdout.write("=" * 60)
        if randomize:
            self.stdout.write(f"🎲 Random Stock Range: {min_stock} - {max_stock}")
        else:
            self.stdout.write(f"📦 Minimum Stock Level: {min_stock}")
        if dry_run:
            self.stdout.write(
                self.style.WARNING("🔍 DRY RUN MODE - No changes will be made")
            )
        self.stdout.write(f"📅 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.stdout.write("-" * 60)

        try:
            # Get all products
            products = Product.objects.all()
            stats['total_products'] = products.count()
            
            self.stdout.write(f"📊 Found {stats['total_products']} products to process")
            self.stdout.write("")

            # Process each product
            with transaction.atomic():
                for i, product in enumerate(products, 1):
                    self.stdout.write(
                        f"[{i}/{stats['total_products']}] Processing: {product.name}"
                    )
                    
                    try:
                        # Try to get existing inventory
                        try:
                            inventory = product.inventory
                            current_stock = inventory.quantity_in_stock

                            # Determine target stock level
                            if randomize:
                                target_stock = random.randint(min_stock, max_stock)
                            else:
                                target_stock = min_stock if current_stock < min_stock else current_stock

                            if randomize or current_stock < min_stock:
                                if not dry_run:
                                    inventory.quantity_in_stock = target_stock
                                    inventory.save()

                                self.stdout.write(
                                    f"   📈 Updated: Stock {current_stock} → {target_stock} {product.unit}"
                                )
                                stats['inventory_updated'] += 1
                            else:
                                self.stdout.write(
                                    f"   ✅ OK: Stock {current_stock} {product.unit}"
                                )
                                stats['no_changes_needed'] += 1
                                
                        except ObjectDoesNotExist:
                            # Create new inventory record
                            target_stock = random.randint(min_stock, max_stock) if randomize else min_stock

                            if not dry_run:
                                Inventory.objects.create(
                                    product=product,
                                    quantity_in_stock=target_stock,
                                    reorder_level=10
                                )

                            self.stdout.write(
                                f"   🆕 Created: Stock 0 → {target_stock} {product.unit}"
                            )
                            stats['inventory_created'] += 1
                            
                    except Exception as e:
                        self.stdout.write(
                            self.style.ERROR(f"   ❌ Error: {e}")
                        )
                        stats['errors'] += 1
                    
                    # Add spacing every 5 products
                    if i % 5 == 0 and i < stats['total_products']:
                        self.stdout.write("")

                # Rollback in dry run mode
                if dry_run:
                    transaction.set_rollback(True)

            # Print summary
            self.stdout.write("")
            self.stdout.write("=" * 60)
            self.stdout.write(self.style.SUCCESS("📋 SUMMARY"))
            self.stdout.write("=" * 60)
            self.stdout.write(f"📦 Total Products: {stats['total_products']}")
            self.stdout.write(f"🆕 Created: {stats['inventory_created']}")
            self.stdout.write(f"📈 Updated: {stats['inventory_updated']}")
            self.stdout.write(f"✅ No Changes: {stats['no_changes_needed']}")
            self.stdout.write(f"❌ Errors: {stats['errors']}")
            
            total_changes = stats['inventory_created'] + stats['inventory_updated']
            if total_changes > 0:
                if dry_run:
                    self.stdout.write(
                        self.style.WARNING(f"🔍 {total_changes} products would be updated")
                    )
                else:
                    self.stdout.write(
                        self.style.SUCCESS(f"✅ {total_changes} products updated successfully")
                    )
            else:
                self.stdout.write("ℹ️ All products already have adequate stock")

            if stats['errors'] > 0:
                self.stdout.write(
                    self.style.ERROR(f"⚠️ {stats['errors']} errors occurred")
                )
                raise CommandError("Some products could not be updated")

            self.stdout.write(f"📅 Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            self.stdout.write("=" * 60)

        except Exception as e:
            raise CommandError(f"Failed to update inventory: {e}")
