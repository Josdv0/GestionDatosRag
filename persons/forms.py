from datetime import date

from django import forms

from .models import Person


class PersonForm(forms.ModelForm):
    birth_date = forms.DateField(
        label='Fecha de nacimiento',
        input_formats=['%d-%m-%Y', '%Y-%m-%d'],
        widget=forms.DateInput(
            attrs={
                'type': 'date',
                'max': date.today().isoformat(),
            }
        ),
    )

    class Meta:
        model = Person
        fields = (
            'document_type',
            'document_number',
            'first_name',
            'second_name',
            'last_names',
            'birth_date',
            'gender',
            'email',
            'mobile',
            'photo',
        )
        widgets = {
            'document_type': forms.Select(),
            'document_number': forms.TextInput(),
            'first_name': forms.TextInput(attrs={'autocomplete': 'given-name'}),
            'second_name': forms.TextInput(attrs={'autocomplete': 'additional-name'}),
            'last_names': forms.TextInput(attrs={'autocomplete': 'family-name'}),
            'gender': forms.Select(),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'mobile': forms.TextInput(
                attrs={'autocomplete': 'tel', 'inputmode': 'tel'}
            ),
            'photo': forms.ClearableFileInput(
                attrs={'accept': 'image/jpeg,image/png'}
            ),
        }

    def clean_document_number(self):
        return self.cleaned_data['document_number'].strip()

    def clean_first_name(self):
        return self.cleaned_data['first_name'].strip()

    def clean_second_name(self):
        return self.cleaned_data['second_name'].strip()

    def clean_last_names(self):
        return self.cleaned_data['last_names'].strip()

    def clean_birth_date(self):
        birth_date = self.cleaned_data['birth_date']
        if birth_date > date.today():
            raise forms.ValidationError(
                'La fecha de nacimiento no puede ser futura.'
            )
        return birth_date

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_mobile(self):
        return self.cleaned_data['mobile'].strip()

    def clean_photo(self):
        photo = self.cleaned_data.get('photo')
        if photo and photo.size > 2 * 1024 * 1024:
            raise forms.ValidationError(
                'La foto no puede superar los 2 MB.'
            )
        return photo
