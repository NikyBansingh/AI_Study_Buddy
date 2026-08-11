from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from . import ai_engine
from .forms import FlashcardForm, NoteForm, SignUpForm, StudySessionForm, SubjectForm
from .models import Flashcard, Note, Quiz, QuizQuestion, StudySession, Subject


def home(request):
    """Public landing page."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'buddy/home.html')


def signup(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome, {user.username} — let's set up your first subject.")
            return redirect('dashboard')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


@login_required
def dashboard(request):
    subjects = Subject.objects.filter(user=request.user)
    total_minutes = StudySession.objects.filter(user=request.user).aggregate(total=Sum('duration_minutes'))['total'] or 0
    total_cards = Flashcard.objects.filter(subject__user=request.user).count()
    mastered = Flashcard.objects.filter(subject__user=request.user, confidence='mastered').count()
    recent_sessions = StudySession.objects.filter(user=request.user)[:5]

    context = {
        'subjects': subjects,
        'total_minutes': total_minutes,
        'total_cards': total_cards,
        'mastered': mastered,
        'recent_sessions': recent_sessions,
    }
    return render(request, 'buddy/dashboard.html', context)


@login_required
def subject_create(request):
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            subject = form.save(commit=False)
            subject.user = request.user
            subject.save()
            messages.success(request, f'"{subject.name}" added.')
            return redirect('subject_detail', pk=subject.pk)
    else:
        form = SubjectForm()
    return render(request, 'buddy/subject_form.html', {'form': form})


@login_required
def subject_detail(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
    notes = subject.notes.all()
    flashcards = subject.flashcards.all()
    quizzes = subject.quizzes.all()
    return render(request, 'buddy/subject_detail.html', {
        'subject': subject,
        'notes': notes,
        'flashcards': flashcards,
        'quizzes': quizzes,
    })


@login_required
def subject_delete(request, pk):
    subject = get_object_or_404(Subject, pk=pk, user=request.user)
    if request.method == 'POST':
        name = subject.name
        subject.delete()
        messages.success(request, f'"{name}" and all its notes/flashcards were deleted.')
        return redirect('dashboard')
    return render(request, 'buddy/confirm_delete.html', {'object': subject, 'label': 'subject'})


@login_required
def note_create(request, subject_pk):
    subject = get_object_or_404(Subject, pk=subject_pk, user=request.user)
    if request.method == 'POST':
        form = NoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.subject = subject
            note.save()
            messages.success(request, 'Note saved. Generate flashcards from it whenever you\'re ready.')
            return redirect('subject_detail', pk=subject.pk)
    else:
        form = NoteForm()
    return render(request, 'buddy/note_form.html', {'form': form, 'subject': subject})


@login_required
def generate_flashcards(request, note_pk):
    note = get_object_or_404(Note, pk=note_pk, subject__user=request.user)
    generated = ai_engine.generate_flashcards_from_text(note.content)

    created = 0
    for card in generated:
        Flashcard.objects.create(
            subject=note.subject,
            note=note,
            question=card['question'],
            answer=card['answer'],
        )
        created += 1

    if created:
        messages.success(request, f'AI generated {created} flashcard(s) from "{note.title}".')
    else:
        messages.warning(request, "Couldn't find enough key terms in that note — try adding more complete sentences.")
    return redirect('subject_detail', pk=note.subject.pk)


@login_required
def flashcard_create(request, subject_pk):
    subject = get_object_or_404(Subject, pk=subject_pk, user=request.user)
    if request.method == 'POST':
        form = FlashcardForm(request.POST)
        if form.is_valid():
            card = form.save(commit=False)
            card.subject = subject
            card.save()
            messages.success(request, 'Flashcard added.')
            return redirect('flashcard_study', subject_pk=subject.pk)
    else:
        form = FlashcardForm()
    return render(request, 'buddy/flashcard_form.html', {'form': form, 'subject': subject})


@login_required
def flashcard_study(request, subject_pk):
    subject = get_object_or_404(Subject, pk=subject_pk, user=request.user)
    cards = list(subject.flashcards.all())
    return render(request, 'buddy/flashcard_study.html', {'subject': subject, 'cards': cards})


@login_required
def flashcard_mark(request, pk):
    card = get_object_or_404(Flashcard, pk=pk, subject__user=request.user)
    level = request.POST.get('confidence')
    if level in dict(Flashcard.CONFIDENCE_CHOICES):
        card.confidence = level
        card.times_reviewed += 1
        card.save()
    return redirect('flashcard_study', subject_pk=card.subject.pk)


@login_required
def flashcard_delete(request, pk):
    card = get_object_or_404(Flashcard, pk=pk, subject__user=request.user)
    subject_pk = card.subject.pk
    if request.method == 'POST':
        card.delete()
        messages.success(request, 'Flashcard removed.')
    return redirect('subject_detail', pk=subject_pk)


@login_required
def quiz_generate(request, subject_pk):
    subject = get_object_or_404(Subject, pk=subject_pk, user=request.user)
    flashcards = list(subject.flashcards.all())

    if len(flashcards) < 2:
        messages.warning(request, 'Add at least 2 flashcards before generating a quiz.')
        return redirect('subject_detail', pk=subject.pk)

    quiz = Quiz.objects.create(subject=subject, title=f"{subject.name} quiz — {timezone.now().strftime('%b %d, %H:%M')}")
    generated = ai_engine.build_quiz_questions(flashcards)

    for q in generated:
        QuizQuestion.objects.create(
            quiz=quiz,
            flashcard=q['flashcard'],
            prompt=q['prompt'],
            option_a=q['options'][0],
            option_b=q['options'][1],
            option_c=q['options'][2],
            option_d=q['options'][3],
            correct_option=q['correct_option'],
        )

    return redirect('quiz_take', pk=quiz.pk)


@login_required
def quiz_take(request, pk):
    quiz = get_object_or_404(Quiz, pk=pk, subject__user=request.user)
    questions = quiz.questions.all()
    return render(request, 'buddy/quiz_take.html', {'quiz': quiz, 'questions': questions})


@login_required
def quiz_submit(request, pk):
    quiz = get_object_or_404(Quiz, pk=pk, subject__user=request.user)
    if request.method != 'POST':
        return redirect('quiz_take', pk=quiz.pk)

    questions = quiz.questions.all()
    total = questions.count()
    correct = 0
    results = []

    for q in questions:
        chosen = request.POST.get(f'question_{q.pk}')
        is_correct = chosen == q.correct_option
        if is_correct:
            correct += 1
        results.append({
            'question': q,
            'chosen': chosen,
            'is_correct': is_correct,
        })

    score = round((correct / total) * 100) if total else 0
    if score > quiz.best_score:
        quiz.best_score = score
        quiz.save()

    return render(request, 'buddy/quiz_result.html', {
        'quiz': quiz,
        'results': results,
        'score': score,
        'correct': correct,
        'total': total,
    })


@login_required
def log_session(request):
    if request.method == 'POST':
        form = StudySessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            # ensure the subject belongs to this user
            if session.subject.user_id == request.user.id:
                session.user = request.user
                session.save()
                messages.success(request, f'Logged {session.duration_minutes} min of focused study. Nice work!')
    return redirect('dashboard')
