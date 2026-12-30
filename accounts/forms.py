from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User

INPUT_CLASS = (
    "block w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 "
    "text-slate-900 shadow-sm placeholder:text-slate-400 focus:border-indigo-500 "
    "focus:outline-none focus:ring-4 focus:ring-indigo-100"
)


class RegistrationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ["username", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        autocomplete = {
            "username": "username",
            "email": "email",
            "password1": "new-password",
            "password2": "new-password",
        }
        for name, field in self.fields.items():
            field.widget.attrs.update(
                {
                    "class": INPUT_CLASS,
                    "autocomplete": autocomplete.get(name, "off"),
                }
            )


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.update(
                {
                    "class": INPUT_CLASS,
                    "autocomplete": (
                        "username" if name == "username" else "current-password"
                    ),
                }
            )
