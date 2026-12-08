from django import forms
from .services.developer_registry_importer import DeveloperRegistryImportError
from .services.developer_registry_upload import (
    validate_developer_registry_uploaded_file,
)


class DeveloperRegistryImportForm(forms.Form):
    """Validate a developer registry source uploaded through the web UI."""

    source_file = forms.FileField(label='Файл ЕРЗ')

    def clean_source_file(self):
        """Return a registry file with safe extension and bounded size."""
        uploaded_file = self.cleaned_data['source_file']
        try:
            validate_developer_registry_uploaded_file(uploaded_file)
        except DeveloperRegistryImportError as exception:
            raise forms.ValidationError(
                str(exception),
                code='invalid_registry_file',
            ) from exception
        return uploaded_file
