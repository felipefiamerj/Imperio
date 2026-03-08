# network/management/commands/create_profile.py

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from network.models import UserProfile

class Command(BaseCommand):
    help = 'Creates a UserProfile for an existing user who does not have one.'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='The username of the user to create a profile for.')

    def handle(self, *args, **kwargs):
        username = kwargs['username']
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            raise CommandError(f'User "{username}" not found.')

        # Check if the profile already exists
        if hasattr(user, 'userprofile'):
            self.stdout.write(self.style.NOTICE(f'User "{username}" already has a profile.'))
            return

        # --- THE FIX ---
        # Create the profile using only the fields that exist in your model.
        UserProfile.objects.create(
            user=user,
            aprovado=True # Mark as approved to allow login
        )

        self.stdout.write(self.style.SUCCESS(f'UserProfile created and approved successfully for user "{username}".'))