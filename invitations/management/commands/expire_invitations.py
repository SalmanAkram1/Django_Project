from django.core.management.base import BaseCommand
from django.utils import timezone
from invitations.models import Invitation

class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        expired = Invitation.objects.filter(
            status='pending',
            expiration_date__lt=timezone.now()
        )
        count = expired.update(status='expired')
        self.stdout.write(f"Marked {count} invitations as expired.")