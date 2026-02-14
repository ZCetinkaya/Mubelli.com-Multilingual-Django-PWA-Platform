from django.urls import path
from .views import FeedbackView, FeedbackThanksView, FeedbackConfirmView

app_name = 'feedback'

urlpatterns = [
    path('thanks/', FeedbackThanksView.as_view(), name='thanks'),
    path("confirm/<uuid:token>/", FeedbackConfirmView.as_view(), name="confirm"),
    path('<str:unit>/<str:location>/', FeedbackView.as_view(), name='ndx')
]
