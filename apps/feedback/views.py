from django.views.generic import CreateView, TemplateView
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext as _
from apps.feedback.models import Feedback
from .forms import FeedbackForm
from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse
from django.shortcuts import get_object_or_404
from django.utils.translation import get_language

class FeedbackView(CreateView):
    template_name = "feedback/ndx.html"
    form_class = FeedbackForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        # URL'deki <str:unit> ve <str:location> değerlerini alıyoruz
        kwargs['unit'] = self.kwargs.get('unit')
        kwargs['location'] = self.kwargs.get('location')
        return kwargs    

    def get_success_url(self):
        return_url = self.request.POST.get("return_url", "/")
        return f"{reverse('feedback:thanks')}?next={return_url}"
    
    def form_valid(self, form):
        feedback = form.save(commit=False)
        feedback.unit = self.kwargs["unit"]
        feedback.location = self.kwargs["location"]
        feedback.page_url = self.request.META.get("HTTP_REFERER", "")
        
        # Kullanıcının mevcut dilini alıp kaydediyoruz
        current_lang = get_language()
        feedback.language = current_lang
        feedback.save()

        confirm_url = self.request.build_absolute_uri(
            reverse("feedback:confirm", args=[feedback.confirm_token])
        )

        # 2. BURASI ÖNEMLİ: E-postayı kullanıcının dilinde gönder
        with translation.override(current_lang):
            subject = str(_("Geri bildiriminizi onaylayın"))
            message = str(
                _("Geri bildiriminizi kaydedebilmemiz için lütfen aşağıdaki linke tıklayın:\n\n{url}")
            ).format(url=confirm_url)

            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[feedback.email],
                fail_silently=False,
            )

        return super().form_valid(form)
    

class FeedbackThanksView(TemplateView):
    template_name = "feedback/thanks.html"


class FeedbackConfirmView(TemplateView):
    template_name = "feedback/confirm.html"

    def get(self, request, token, *args, **kwargs):
        feedback = get_object_or_404(Feedback, confirm_token=token)

        if not feedback.is_confirmed:
            feedback.is_confirmed = True
            feedback.save(update_fields=["is_confirmed"])

        self.extra_context = {
            "user_email": feedback.email
        }

        return super().get(request, *args, **kwargs)
