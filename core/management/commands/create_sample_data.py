"""
Django management command to create sample data for testing.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import ServiceCategory, Location, Notification
from datetime import timedelta
from django.utils import timezone


class Command(BaseCommand):
    help = 'Create sample data for testing and development'

    def add_arguments(self, parser):
        parser.add_argument(
            '--users',
            type=int,
            default=5,
            help='Number of sample users to create',
        )
        parser.add_argument(
            '--categories',
            type=int,
            default=9,
            help='Number of service categories to create',
        )
        parser.add_argument(
            '--locations',
            type=int,
            default=10,
            help='Number of locations to create',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Creating sample data...'))
        
        # Create sample users
        users_created = 0
        for i in range(options['users']):
            username = f'testuser{i+1}'
            if not User.objects.filter(username=username).exists():
                User.objects.create_user(
                    username=username,
                    email=f'{username}@example.com',
                    password='testpass123',
                    first_name=f'Test {i+1}',
                    last_name='User'
                )
                users_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'Created {users_created} users'))
        
        # Create service categories
        categories_data = [
            {'name': 'Ovqatlanish joylari', 'icon': 'fa-utensils', 'color': '#FF6B6B'},
            {'name': 'Sartarosh / Go\'zallik', 'icon': 'fa-cut', 'color': '#FF8E8E'},
            {'name': 'Stomatologiya / Klinikalar', 'icon': 'fa-tooth', 'color': '#4ECDC4'},
            {'name': 'Uyga chaqirish', 'icon': 'fa-home', 'color': '#FFE66D'},
            {'name': 'Transport / Taxi', 'icon': 'fa-car', 'color': '#95E1D3'},
            {'name': 'Tozalash / Maishiy', 'icon': 'fa-broom', 'color': '#AA96DA'},
            {'name': 'Ijtimoiy yordam', 'icon': 'fa-hands-helping', 'color': '#FCBAD3'},
            {'name': 'Mahalliy e\'lonlar', 'icon': 'fa-bullhorn', 'color': '#A8E6CF'},
            {'name': 'Favqulodda xizmatlar', 'icon': 'fa-ambulance', 'color': '#FF6B6B'},
        ]
        
        categories_created = 0
        for cat_data in categories_data[:options['categories']]:
            if not ServiceCategory.objects.filter(name=cat_data['name']).exists():
                ServiceCategory.objects.create(**cat_data)
                categories_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'Created {categories_created} categories'))
        
        # Create sample locations (Tashkent area)
        locations_data = [
            {'name': 'Toshkent markazi', 'latitude': 41.2995, 'longitude': 69.2401, 'district': 'Yunusobod', 'region': 'Toshkent shahri', 'address': 'Amir Temur ko\'chasi, 1'},
            {'name': 'Chilonzor tumani', 'latitude': 41.2808, 'longitude': 69.2037, 'district': 'Chilonzor', 'region': 'Toshkent shahri', 'address': 'Chilonzor ko\'chasi, 15'},
            {'name': 'Olmazor tumani', 'latitude': 41.3111, 'longitude': 69.2797, 'district': 'Olmazor', 'region': 'Toshkent shahri', 'address': 'Navoiy ko\'chasi, 20'},
            {'name': 'Yunusobod tumani', 'latitude': 41.3156, 'longitude': 69.2403, 'district': 'Yunusobod', 'region': 'Toshkent shahri', 'address': 'Farobiy ko\'chasi, 5'},
            {'name': 'Mirzo Ulug\'bek tumani', 'latitude': 41.3056, 'longitude': 69.2203, 'district': 'Mirzo Ulug\'bek', 'region': 'Toshkent shahri', 'address': 'Bunyodkor ko\'chasi, 10'},
        ]
        
        locations_created = 0
        for loc_data in locations_data[:options['locations']]:
            if not Location.objects.filter(name=loc_data['name']).exists():
                Location.objects.create(**loc_data)
                locations_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'Created {locations_created} locations'))
        
        # Create sample notifications
        users = User.objects.all()[:3]
        for user in users:
            Notification.objects.create(
                user=user,
                notification_type='system',
                title='Xush kelibsiz!',
                message='Raqamli Tuproqqal\'a platformasiga xush kelibsiz!',
                is_read=False
            )
            Notification.objects.create(
                user=user,
                notification_type='promotion',
                title='Yangi aksiya',
                message='Barcha xizmatlar uchun 10% chegirma!',
                is_read=False
            )
        
        self.stdout.write(self.style.SUCCESS('Created sample notifications'))
        
        self.stdout.write(self.style.SUCCESS('\n✅ Sample data created successfully!'))
        self.stdout.write(self.style.WARNING('\nNote: Use these credentials to login:'))
        self.stdout.write('Username: testuser1')
        self.stdout.write('Password: testpass123')

