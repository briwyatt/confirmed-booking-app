from django import forms

from .models import Booking


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ("name", "email", "phone")
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-slate-900 focus:outline-none",
                    "placeholder": "Your name",
                    "autocomplete": "name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-slate-900 focus:outline-none",
                    "placeholder": "you@example.com",
                    "autocomplete": "email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-slate-900 focus:outline-none",
                    "placeholder": "(555) 555-5555",
                    "autocomplete": "tel",
                }
            ),
        }
