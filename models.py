from django.conf import settings
from django.db import models
from django.urls import reverse


SUBJECT_COLORS = [
    ('#C9A66B', 'Amber'),
    ('#5B8A72', 'Sage'),
    ('#B4654A', 'Clay'),
    ('#5C7AA0', 'Slate Blue'),
    ('#8B6BAE', 'Plum'),
]


class Subject(models.Model):
    """A course or topic the user is studying, e.g. 'Organic Chemistry'."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subjects')
    name = models.CharField(max_length=120)
    color = models.CharField(max_length=7, choices=SUBJECT_COLORS, default='#C9A66B')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('subject_detail', args=[self.pk])

    @property
    def flashcard_count(self):
        return self.flashcards.count()

    @property
    def mastered_count(self):
        return self.flashcards.filter(confidence='mastered').count()

    @property
    def mastery_percent(self):
        total = self.flashcard_count
        if not total:
            return 0
        return round((self.mastered_count / total) * 100)

    @property
    def total_study_minutes(self):
        return sum(s.duration_minutes for s in self.sessions.all())


class Note(models.Model):
    """Raw study notes a user pastes in for a subject."""
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='notes')
    title = models.CharField(max_length=150)
    content = models.TextField(help_text="Paste your notes here. The AI generator will build flashcards from this text.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Flashcard(models.Model):
    """A single question/answer flashcard, generated or hand-written."""
    CONFIDENCE_CHOICES = [
        ('new', 'New'),
        ('learning', 'Still learning'),
        ('mastered', 'Mastered'),
    ]

    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='flashcards')
    note = models.ForeignKey(Note, on_delete=models.SET_NULL, null=True, blank=True, related_name='flashcards')
    question = models.CharField(max_length=500)
    answer = models.CharField(max_length=500)
    confidence = models.CharField(max_length=10, choices=CONFIDENCE_CHOICES, default='new')
    times_reviewed = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.question


class Quiz(models.Model):
    """A multiple-choice quiz auto-built from a subject's flashcards."""
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='quizzes')
    title = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)
    best_score = models.PositiveIntegerField(default=0)  # percent, 0-100

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'quizzes'

    def __str__(self):
        return self.title


class QuizQuestion(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    flashcard = models.ForeignKey(Flashcard, on_delete=models.CASCADE, related_name='+')
    prompt = models.CharField(max_length=500)
    option_a = models.CharField(max_length=200)
    option_b = models.CharField(max_length=200)
    option_c = models.CharField(max_length=200)
    option_d = models.CharField(max_length=200)
    correct_option = models.CharField(max_length=1, choices=[('a', 'A'), ('b', 'B'), ('c', 'C'), ('d', 'D')])

    def options(self):
        return [
            ('a', self.option_a),
            ('b', self.option_b),
            ('c', self.option_c),
            ('d', self.option_d),
        ]


class StudySession(models.Model):
    """A logged Pomodoro-style study block, for the progress dashboard."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sessions')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name='sessions')
    duration_minutes = models.PositiveIntegerField(default=25)
    started_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"{self.subject.name} · {self.duration_minutes} min"
