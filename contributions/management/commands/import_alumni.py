from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from contributions.models import Alumnus, UserProfile
import csv

class Command(BaseCommand):
    help = 'Import alumni from R-processed CSV'
    
    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str)
    
    def handle(self, *args, **options):
        csv_file = options['csv_file']
        
        with open(csv_file, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            
            for i, row in enumerate(reader, 1):
                try:
                    self.import_alumnus(row)
                    if i % 10 == 0:
                        self.stdout.write(f"Processed {i} records...")
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"Error row {i}: {e}"))
        
        self.stdout.write(self.style.SUCCESS("Import completed!"))
    
    def import_alumnus(self, row):
        username = row['username']
        email = row['email'] or f"{username}@alumni.com"
        
        # Create user
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': email,
                'first_name': row.get('first_name', '')[:30],
                'last_name': row.get('last_name', '')[:30]
            }
        )
        
        if created:
            user.set_password(row['password'])
            user.save()
        
        # Create alumnus
        alumnus, created = Alumnus.objects.get_or_create(
            user=user,
            defaults={
                'full_name': row['full_name'],
                'contact': row.get('contact', '')[:20],
                'email': email
            }
        )
        
        # Create user profile
        UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'is_leader': bool(int(row.get('is_leader', 0))),
                'phone_number': row.get('contact', '')[:15]
            }
        )