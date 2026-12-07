"""Виджеты импорта/экспорта: справочники по имени, метки выбора, M2M."""
from django.core.exceptions import ValidationError
from import_export import widgets


class ChoiceLabelWidget(widgets.Widget):
    """Принимает и код, и русскую метку; экспортирует русскую метку."""

    def __init__(self, choices, default=None):
        self.choices = list(choices)
        self.default = default

    def clean(self, value, row=None, **kwargs):
        text = ("" if value is None else str(value)).strip()
        if not text:
            return self.default
        for code, label in self.choices:
            if text.lower() in (str(code).lower(), str(label).lower()):
                return code
        allowed = ", ".join(str(label) for _, label in self.choices)
        raise ValidationError(f"Недопустимое значение «{text}». Допустимо: {allowed}.")

    def render(self, value, obj=None, **kwargs):
        if value in (None, ""):
            return ""
        for code, label in self.choices:
            if str(code) == str(value):
                return label
        return str(value)


class AutoCreateFKWidget(widgets.ForeignKeyWidget):
    """Ищет справочник по имени и создаёт, если не найден."""

    def clean(self, value, row=None, **kwargs):
        text = ("" if value is None else str(value)).strip()
        if not text:
            return None
        obj = self.model.objects.filter(**{f"{self.field}__iexact": text}).first()
        if obj is None:
            obj = self.model.objects.create(**{self.field: text})
        return obj


class SubnetFKWidget(widgets.ForeignKeyWidget):
    def clean(self, value, row=None, **kwargs):
        from apps.catalog.models import Subnet
        from apps.core.utils import normalize_cidr

        text = ("" if value is None else str(value)).strip()
        if not text:
            return None
        try:
            cidr = normalize_cidr(text)
        except ValidationError as exc:
            raise ValidationError(f"Некорректная подсеть: {text}") from exc
        obj = Subnet.objects.filter(cidr=cidr).first()
        if obj is None:
            obj = Subnet.objects.create(cidr=cidr)
        return obj


class PersonFKWidget(widgets.ForeignKeyWidget):
    """Сотрудники не создаются автоматически — только поиск по ФИО."""

    def clean(self, value, row=None, **kwargs):
        from apps.accounts.models import Person

        text = ("" if value is None else str(value)).strip()
        if not text:
            return None
        obj = Person.objects.filter(full_name__iexact=text).first()
        if obj is None:
            raise ValidationError(
                f"Сотрудник «{text}» не найден. Создайте его в разделе «Сотрудники» и повторите импорт."
            )
        return obj


class StrictFKWidget(widgets.ForeignKeyWidget):
    """Ищет объект по имени, но не создаёт его; даёт понятную ошибку."""

    label = "Объект"

    def clean(self, value, row=None, **kwargs):
        text = ("" if value is None else str(value)).strip()
        if not text:
            return None
        obj = self.model.objects.filter(**{f"{self.field}__iexact": text}).first()
        if obj is None:
            raise ValidationError(
                f"{self.label} «{text}» не найден. Создайте его в соответствующем разделе и повторите импорт."
            )
        return obj


class HostServerFKWidget(StrictFKWidget):
    label = "Сервер"



class AutoCreateM2MWidget(widgets.ManyToManyWidget):
    def clean(self, value, row=None, **kwargs):
        if not value:
            return []
        names = [v.strip() for v in str(value).replace(";", ",").split(",") if v.strip()]
        result = []
        for name in names:
            obj = self.model.objects.filter(**{f"{self.field}__iexact": name}).first()
            if obj is None:
                obj = self.model.objects.create(**{self.field: name})
            result.append(obj)
        return result
