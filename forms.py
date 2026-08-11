from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Subject, Note, Flashcard, StudySession


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ['name', 'color']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. Organic Chemistry'}),
            'color': forms.RadioSelect,
        }


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Chapter 4 — Cell Respiration'}),
            'content': forms.Textarea(attrs={
                'rows': 12,
                'placeholder': 'Paste your notes here. The more complete the sentences, the better the generated flashcards.'
            }),
        }


class FlashcardForm(forms.ModelForm):
    class Meta:
        model = Flashcard
        fields = ['question', 'answer']
        widgets = {
            'question': forms.TextInput(attrs={'placeholder': 'Question'}),
            'answer': forms.TextInput(attrs={'placeholder': 'Answer'}),
        }


class StudySessionForm(forms.ModelForm):
    class Meta:
        model = StudySession
        fields = ['subject', 'duration_minutes']
