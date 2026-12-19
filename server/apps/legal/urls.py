from django.urls import path
from .views import AgreementTemplateListView, AgreementListCreateView, AgreementRespondView
urlpatterns = [
    path("templates/", AgreementTemplateListView.as_view(), name="agreement-templates"),
    path("", AgreementListCreateView.as_view(), name="agreement-list-create"),
    path("<uuid:public_id>/respond/", AgreementRespondView.as_view(), name="agreement-respond"),
]
