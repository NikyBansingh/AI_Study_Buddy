from django.contrib import admin

from .models import Subject, Note, Flashcard, Quiz, QuizQuestion, StudySession


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'flashcard_count', 'mastery_percent', 'created_at')
    list_filter = ('user',)
    search_fields = ('name',)


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'created_at')
    search_fields = ('title', 'content')


@admin.register(Flashcard)
class FlashcardAdmin(admin.ModelAdmin):
    list_display = ('question', 'answer', 'subject', 'confidence', 'times_reviewed')
    list_filter = ('confidence', 'subject')


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'subject', 'best_score', 'created_at')


admin.site.register(QuizQuestion)
admin.site.register(StudySession)
