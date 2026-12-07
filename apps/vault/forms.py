from django import forms

from .models import Credential


class CredentialAdminForm(forms.ModelForm):
    secret = forms.CharField(
        label="Пароль/секрет",
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "placeholder": "••••••"}),
        help_text="Оставьте пустым, чтобы не менять текущий секрет.",
    )
    recovery_note = forms.CharField(
        label="Код восстановления",
        required=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "placeholder": "••••••"}),
        help_text="Например, резервные коды 2FA. Оставьте пустым, чтобы не менять.",
    )

    class Meta:
        model = Credential
        fields = "__all__"
        exclude = ("secret_encrypted", "recovery_note_encrypted")

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.cleaned_data.get("secret"):
            obj.set_secret(self.cleaned_data["secret"])
        if self.cleaned_data.get("recovery_note"):
            obj.set_recovery_note(self.cleaned_data["recovery_note"])
        if commit:
            obj.save()
            self.save_m2m()
        return obj
