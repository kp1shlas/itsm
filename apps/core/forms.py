from django import forms


class BulkCreateForm(forms.Form):
    base = forms.ModelChoiceField(queryset=None, label="Образец (на основе какой записи)")
    count = forms.IntegerField(
        label="Количество копий", min_value=1, max_value=100, initial=5,
        help_text="От 1 до 100",
    )
    start_index = forms.IntegerField(label="Начальный номер", min_value=0, initial=1)
    name_template = forms.CharField(
        label="Шаблон имени",
        max_length=200,
        initial="{name}-{n}",
        help_text='{name} — имя образца, {n} — номер, {n:02} — номер с ведущими нулями (например srv-{n:02} → srv-01).',
    )

    def __init__(self, *args, model=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["base"].queryset = model.objects.all()
