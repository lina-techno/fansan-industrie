from django import forms
from .models import ContactMessage


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "company", "subject", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Votre nom complet"}),
            "email": forms.EmailInput(attrs={"placeholder": "vous@exemple.com"}),
            "phone": forms.TextInput(attrs={"placeholder": "+213 ..."}),
            "company": forms.TextInput(attrs={"placeholder": "Nom de votre société (optionnel)"}),
            "subject": forms.TextInput(attrs={"placeholder": "Objet de votre demande"}),
            "message": forms.Textarea(attrs={"placeholder": "Décrivez votre besoin...", "rows": 6}),
        }
