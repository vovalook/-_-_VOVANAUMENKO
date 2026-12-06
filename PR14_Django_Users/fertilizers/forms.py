from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Fertilizer, FertilizerFlower, Flower


RECOMMENDATION_SORTS = {
    'fertilizer': ('fertilizer__name', 'По удобрению'),
    'flower': ('flower__name', 'По цветку'),
    'date': ('application_date', 'Сначала ранние даты'),
    'date_desc': ('-application_date', 'Сначала поздние даты'),
}


class RecommendationFilterForm(forms.Form):
    status = forms.ChoiceField(
        label='Статус', choices=[*FertilizerFlower.Status.choices, ('all', 'Все статусы')],
        initial=FertilizerFlower.Status.ACTIVE, required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    flower = forms.ModelChoiceField(
        label='Цветок', queryset=Flower.objects.all(), empty_label='Все цветы', required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    fertilizer = forms.ModelChoiceField(
        label='Удобрение', queryset=Fertilizer.objects.only('name'),
        empty_label='Все удобрения', required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    date = forms.DateField(
        label='Дата применения', required=False, input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'class': 'form-control'}),
    )
    sort = forms.ChoiceField(
        label='Сортировка', choices=[(key, label) for key, (_, label) in RECOMMENDATION_SORTS.items()],
        initial='fertilizer', required=False, widget=forms.Select(attrs={'class': 'form-select'}),
    )


class RecommendationForm(forms.ModelForm):
    conflict_message = 'Для этого цветка уже запланирована такая подкормка на выбранную дату.'

    application_date = forms.DateField(
        label='Дата применения', input_formats=['%Y-%m-%d'],
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date', 'class': 'form-control'}),
    )

    class Meta:
        model = FertilizerFlower
        fields = ['flower', 'fertilizer', 'application_date', 'note']
        widgets = {
            'flower': forms.Select(attrs={'class': 'form-select'}),
            'fertilizer': forms.Select(attrs={'class': 'form-select'}),
            'note': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 3, 'placeholder': 'Например, подкормить после полива',
            }),
        }

    def clean_application_date(self):
        date = self.cleaned_data['application_date']
        if date < timezone.localdate():
            raise ValidationError('Дата применения не может быть в прошлом.', code='past_date')
        return date

    def has_conflict(self):
        flower = self.cleaned_data.get('flower')
        fertilizer = self.cleaned_data.get('fertilizer')
        date = self.cleaned_data.get('application_date')
        if flower is None or fertilizer is None or date is None:
            return False
        return FertilizerFlower.objects.active().filter(
            flower=flower, fertilizer=fertilizer, application_date=date,
        ).exclude(pk=self.instance.pk).exists()

    def clean(self):
        cleaned_data = super().clean()
        if self.has_conflict():
            raise ValidationError(self.conflict_message, code='active_duplicate')
        return cleaned_data


class FertilizerImageForm(forms.ModelForm):
    class Meta:
        model = Fertilizer
        fields = ['image']
        widgets = {'image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'})}
