"""Сервисные функции клонирования и генерации имён."""
import re


def render_name_template(template: str, base_name: str, n: int) -> str:
    out = template.replace("{name}", base_name)

    def repl(match):
        spec = match.group(1)
        if spec:
            width = int(spec)
            return str(n).zfill(width)
        return str(n)

    out = re.sub(r"\{n(?::([0-9]+))?\}", repl, out)
    return out


def build_clone_fields(model, obj, exclude):
    """Возвращает dict полей для копирования (без pk, auto_now, excluded)."""
    data = {}
    for field in model._meta.fields:
        if field.primary_key or field.auto_created:
            continue
        if field.name in exclude:
            continue
        if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
            continue
        value = getattr(obj, field.name)
        if value is None:
            continue
        # Для ForeignKey присваиваем объект, а не PK
        data[field.name] = value
    return data


def clone_instance(model, obj, exclude, overrides=None, copy_m2m=True):
    """Создаёт копию объекта. overrides — dict полей для переопределения."""
    data = build_clone_fields(model, obj, exclude)
    if overrides:
        data.update(overrides)
    instance = model(**data)
    instance.save()
    if copy_m2m:
        for field in model._meta.many_to_many:
            if field.name in exclude:
                continue
            manager = getattr(instance, field.name)
            manager.set(getattr(obj, field.name).all())
    return instance
