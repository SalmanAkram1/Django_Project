from django.db import models
from django.utils import timezone
from uuid import uuid4

class Invitation(models.Model):
    PENDING = 'pending'
    ACCEPTED = 'accepted'
    CANCELLED = 'cancelled'
    EXPIRED = 'expired'
    STATUS_CHOICES = [(s, s.title()) for s in [PENDING, ACCEPTED, CANCELLED, EXPIRED]]

    name = models.CharField(max_length=100)
    email = models.EmailField()
    tenant = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    token = models.UUIDField(default=uuid4, unique=True)
    expiration_date = models.DateTimeField()
    metadata = models.JSONField(default=dict)

    def save(self, *args, **kwargs):
        if not self.pk:
            self.expiration_date = timezone.now() + timezone.timedelta(days=7)
        super().save(*args, **kwargs)