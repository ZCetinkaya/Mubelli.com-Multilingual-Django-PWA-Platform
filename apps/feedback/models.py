from django.db import models
import uuid
from django.utils.translation import gettext_lazy as _

# Create your models here.
class Feedback(models.Model):
    FEEDBACK_TYPE = (
        ("bug", _("Hata")),
        ("suggestion", _("Öneri")),
    )

    type = models.CharField(max_length=20, choices=FEEDBACK_TYPE)
    email = models.EmailField()
    message = models.TextField()

    unit = models.CharField(max_length=50)
    location = models.CharField(max_length=100)

    page_url = models.URLField()
    language = models.CharField(max_length=5)

    is_confirmed = models.BooleanField(default=False)
    confirm_token = models.UUIDField(default=uuid.uuid4, editable=False)

    created_at = models.DateTimeField(auto_now_add=True)
