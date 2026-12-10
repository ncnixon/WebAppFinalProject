from django import forms
from .models import Event, RSVP

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'start_date_time', 'end_date_time', 'location', 'description', 'private']
        widgets = {
            'start_date_time': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M', 
                attrs={'type': 'datetime-local'},
            ),
            'end_date_time': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M', 
                attrs={'type': 'datetime-local'},
            ),
            'title': forms.TextInput(
                attrs={'class': 'form-control w-50'}
            ),

        }

        def clean(self):
            cleaned_data = super().clean()

            start = cleaned_data.get('start_date_time')
            end = cleaned_data.get('end_date_time')

            if start and end:
                if start >= end:
                    self.add_error(
                        'end_date_time',
                        'End date and time must be after the start date and time.'
                    )

            return cleaned_data

class RSVPForm(forms.ModelForm):
    class Meta:
        model = RSVP
        fields = ('signup',)
