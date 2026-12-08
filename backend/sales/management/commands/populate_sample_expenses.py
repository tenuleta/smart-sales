from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import models
from sales.models import Expense
from datetime import datetime, timedelta
from decimal import Decimal
import random

class Command(BaseCommand):
    help = 'Populate sample expense data for testing financial reports'

    def handle(self, *args, **options):
        # Get or create a user for expenses
        try:
            user = User.objects.filter(is_superuser=True).first()
            if not user:
                user = User.objects.first()
            if not user:
                self.stdout.write(self.style.ERROR('No users found. Please create a user first.'))
                return
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error finding user: {e}'))
            return

        # Sample expense data
        sample_expenses = [
            # Rent & Utilities
            {'description': 'Office Rent - January', 'amount': 2500.00, 'category': 'rent', 'vendor': 'Property Management Co'},
            {'description': 'Electricity Bill', 'amount': 450.00, 'category': 'rent', 'vendor': 'Electric Company'},
            {'description': 'Internet & Phone', 'amount': 180.00, 'category': 'rent', 'vendor': 'Telecom Provider'},
            {'description': 'Water & Sewage', 'amount': 120.00, 'category': 'rent', 'vendor': 'Water Department'},
            
            # Salaries & Benefits
            {'description': 'Sales Team Salaries', 'amount': 8500.00, 'category': 'salaries', 'vendor': 'Payroll'},
            {'description': 'Management Salaries', 'amount': 6200.00, 'category': 'salaries', 'vendor': 'Payroll'},
            {'description': 'Health Insurance', 'amount': 1200.00, 'category': 'salaries', 'vendor': 'Insurance Co'},
            {'description': 'Retirement Contributions', 'amount': 850.00, 'category': 'salaries', 'vendor': 'Retirement Fund'},
            
            # Marketing & Advertising
            {'description': 'Google Ads Campaign', 'amount': 1200.00, 'category': 'marketing', 'vendor': 'Google'},
            {'description': 'Social Media Marketing', 'amount': 800.00, 'category': 'marketing', 'vendor': 'Marketing Agency'},
            {'description': 'Print Advertisements', 'amount': 650.00, 'category': 'marketing', 'vendor': 'Print Media'},
            {'description': 'Trade Show Booth', 'amount': 2200.00, 'category': 'marketing', 'vendor': 'Event Company'},
            
            # Office Supplies
            {'description': 'Office Stationery', 'amount': 180.00, 'category': 'supplies', 'vendor': 'Office Depot'},
            {'description': 'Printer Paper & Ink', 'amount': 220.00, 'category': 'supplies', 'vendor': 'Staples'},
            {'description': 'Cleaning Supplies', 'amount': 95.00, 'category': 'supplies', 'vendor': 'Cleaning Co'},
            
            # Equipment & Maintenance
            {'description': 'Computer Maintenance', 'amount': 450.00, 'category': 'equipment', 'vendor': 'IT Services'},
            {'description': 'Office Furniture', 'amount': 1200.00, 'category': 'equipment', 'vendor': 'Furniture Store'},
            {'description': 'Software Licenses', 'amount': 680.00, 'category': 'equipment', 'vendor': 'Software Co'},
            
            # Travel & Transportation
            {'description': 'Business Travel', 'amount': 850.00, 'category': 'travel', 'vendor': 'Travel Agency'},
            {'description': 'Fuel & Vehicle Maintenance', 'amount': 320.00, 'category': 'travel', 'vendor': 'Gas Station'},
            {'description': 'Client Meeting Expenses', 'amount': 180.00, 'category': 'travel', 'vendor': 'Restaurant'},
            
            # Professional Services
            {'description': 'Legal Consultation', 'amount': 1500.00, 'category': 'professional', 'vendor': 'Law Firm'},
            {'description': 'Accounting Services', 'amount': 800.00, 'category': 'professional', 'vendor': 'CPA Firm'},
            {'description': 'Business Consulting', 'amount': 1200.00, 'category': 'professional', 'vendor': 'Consulting Co'},
            
            # Insurance
            {'description': 'Business Insurance', 'amount': 650.00, 'category': 'insurance', 'vendor': 'Insurance Co'},
            {'description': 'Equipment Insurance', 'amount': 280.00, 'category': 'insurance', 'vendor': 'Insurance Co'},
            
            # Taxes & Fees
            {'description': 'Business License Fee', 'amount': 350.00, 'category': 'taxes', 'vendor': 'City Hall'},
            {'description': 'Property Tax', 'amount': 1200.00, 'category': 'taxes', 'vendor': 'Tax Department'},
            
            # Other Expenses
            {'description': 'Bank Fees', 'amount': 45.00, 'category': 'other', 'vendor': 'Bank'},
            {'description': 'Miscellaneous Expenses', 'amount': 120.00, 'category': 'other', 'vendor': 'Various'},
        ]

        # Create expenses for the last 90 days
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=90)
        
        created_count = 0
        
        for i in range(90):  # Create expenses for each day
            current_date = start_date + timedelta(days=i)
            
            # Randomly select 1-3 expenses per day
            num_expenses = random.randint(1, 3)
            daily_expenses = random.sample(sample_expenses, min(num_expenses, len(sample_expenses)))
            
            for expense_data in daily_expenses:
                # Add some randomness to amounts (±20%)
                base_amount = Decimal(str(expense_data['amount']))
                variation = random.uniform(0.8, 1.2)
                final_amount = base_amount * Decimal(str(variation))
                
                expense = Expense.objects.create(
                    description=expense_data['description'],
                    amount=final_amount.quantize(Decimal('0.01')),
                    category=expense_data['category'],
                    date=current_date,
                    vendor=expense_data['vendor'],
                    receipt_number=f"RCP-{random.randint(1000, 9999)}",
                    notes=f"Sample expense for {current_date}",
                    created_by=user
                )
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {created_count} sample expenses from {start_date} to {end_date}'
            )
        )
        
        # Show summary by category
        self.stdout.write('\nExpense Summary by Category:')
        categories = Expense.objects.values('category').distinct()
        for cat in categories:
            category = cat['category']
            total = Expense.objects.filter(category=category).aggregate(
                total=models.Sum('amount')
            )['total'] or 0
            count = Expense.objects.filter(category=category).count()
            category_display = dict(Expense.EXPENSE_CATEGORIES).get(category, category)
            self.stdout.write(f'  {category_display}: ${total:,.2f} ({count} expenses)')
