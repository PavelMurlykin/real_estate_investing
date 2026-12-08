from django import forms
from django.core.exceptions import ValidationError


class DeveloperMortgageProgramImportForm(forms.Form):
    """Validates an uploaded normalized developer program workbook."""

    maximum_file_size = 15 * 1024 * 1024
    workbook_file = forms.FileField(
        label='Файл XLSX',
        widget=forms.ClearableFileInput(
            attrs={
                'accept': '.xlsx',
                'class': 'form-control',
            }
        ),
    )

    def clean_workbook_file(self):
        """Reject unsupported extensions and unexpectedly large files."""
        workbook_file = self.cleaned_data['workbook_file']
        if not workbook_file.name.casefold().endswith('.xlsx'):
            raise ValidationError('Поддерживаются только файлы XLSX.')
        if workbook_file.size > self.maximum_file_size:
            raise ValidationError(
                'Размер файла не должен превышать 15 МБ.'
            )
        return workbook_file
