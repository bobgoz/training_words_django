"""Модуль содержащий Views приложения Training."""

import csv
import io
import logging
from datetime import UTC, datetime, timezone
from random import shuffle

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    TemplateView,
    UpdateView,
)
from phrase.constants import MIN_ACTIVE_PHRASES
from phrase.models import Phrase

from .constants import MIN_ACTIVE_WORDS
from .forms import (
    CreateWordForm,
    CSVUploadForm,
    EditWordForm,
    TrainingSettingsForm,
)
from .mixins import (
    BaseShowingViewMixin,
    WordAcessMixin,
)
from .models import TrainingSession, Word
from .services import clean_session

logger = logging.getLogger(__name__)


class WordCreateView(LoginRequiredMixin, CreateView):
    """Вью для создания слов."""

    model = Word
    template_name = 'training/create_word.html'
    form_class = CreateWordForm
    success_url = reverse_lazy('add_word')

    def form_valid(self, form):
        """Очистка данных формы."""
        form.instance.user = self.request.user
        try:
            response = super().form_valid(form)
            messages.success(self.request, 'Слово добавлено!')
            return response
        except Exception as e:  # noqa: BLE001
            logger.warning(f'Ошибка: {e}')
            messages.warning(
                self.request, 'Возникла ошибка на стороне сервера.'
            )
            return self.form_invalid(form)

    def get_form_kwargs(self):
        """Передача объекта request в форму."""
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['file_form'] = CSVUploadForm()
        return context


class ShowActiveWordsView(BaseShowingViewMixin):
    """Вью для отображения активных слов."""

    page_title = 'Активные слова (участвуют в тренировке)'
    empty_message = 'Нет активных слов'

    def get_queryset(self):
        """Возвращает список активных слов."""
        queryset = Word.words.is_active(self.request.user)
        return self.apply_erdering(queryset)

    def get_context_data(self, **kwargs):
        """Передача count_words в контекст."""
        context = super().get_context_data(**kwargs)
        context['count_words'] = Word.words.count_active(self.request.user)
        return context


class ShowInactiveWordsView(BaseShowingViewMixin):
    """Вью для отображения новых слов."""

    page_title = 'Новые слова, в ожидании изучения'
    empty_message = 'Нет новых слов'

    def get_queryset(self):
        """Возвращает список неактивных слов."""
        queryset = Word.words.inactive(self.request.user)
        return self.apply_erdering(queryset)

    def get_context_data(self, **kwargs):
        """Передача данных в контекст."""
        kwargs['count_words'] = Word.words.count_inactive(self.request.user)
        return super().get_context_data(**kwargs)


class ShowLearnedView(BaseShowingViewMixin):
    """Вью для просмотра выученных слов."""

    page_title = 'Выученные слова'
    empty_message = 'Нет выученных слов'

    def get_queryset(self):
        """Возвращает список выученных слов."""
        queryset = Word.words.is_learned(self.request.user)
        return self.apply_erdering(queryset)

    def get_context_data(self, **kwargs):
        """Передача данных в контекст.

        count_words - количество слов.
        """
        kwargs['count_words'] = Word.words.count_all_learned(self.request.user)
        return super().get_context_data(**kwargs)


class DetailWordView(
    LoginRequiredMixin,
    WordAcessMixin,
    DetailView,
):
    """Вью для детального отображения."""

    model = Word
    template_name = 'training/detail_word.html'
    slug_url_kwarg = 'slug_word'
    slug_field = 'slug'


class DeleteWordView(
    LoginRequiredMixin,
    WordAcessMixin,
    DeleteView,
):
    """Вью для удаления слов."""

    model = Word
    slug_url_kwarg = 'slug_word'
    context_object_name = 'word'
    # Нет шаблона подтверждения удаления,
    # подтверждение осуществляется через
    # всплывающее окно в браузере.
    template_name = None
    success_url = reverse_lazy('active_words')

    def form_valid(self, form):
        """Отправка сообщения при успешном действии."""
        response = super().form_valid(form)
        messages.success(self.request, 'Удалено!')
        return response


class EditWordView(
    WordAcessMixin,
    UpdateView,
):
    """Редактирование слов."""

    model = Word
    template_name = 'training/edit_word.html'
    form_class = EditWordForm
    slug_url_kwarg = 'slug_word'

    def form_valid(self, form):
        """Очистка данных  формы.

        Выброс исключения если объект существует.
        """
        try:
            response = super().form_valid(form)
            messages.success(self.request, 'Успешно!')
            return response
        except Exception as e:  # noqa: BLE001
            logger.warning(f'Ошибка: {e}')
            messages.warning(self.request, 'Возникла ошибка.')
            return self.form_invalid(form)


class SearchView(BaseShowingViewMixin):
    """Вью для поиска."""

    page_title = 'Результат поиска'
    empty_message = 'Слов с таким ключевым словом не найдено'

    def get_queryset(self):
        """Возвращает результат поиска."""
        query = self.request.GET.get('q', '').strip()
        if query:
            return Word.objects.filter(
                word__icontains=query,
                user=self.request.user,
            )
        return Word.objects.none()


class TestingSetupView(LoginRequiredMixin, View):
    """Настройка и начало тестирования."""

    def get(self, request):
        """Показать форму настроек."""
        clean_session(request)
        user = request.user

        Word.ensure_min_active_items(user, MIN_ACTIVE_WORDS)
        Phrase.ensure_min_active_items(user, MIN_ACTIVE_PHRASES)

        form = TrainingSettingsForm(user=request.user)
        return render(request, 'training/testing/testing_start.html', {'form': form})

    def post(self, request):
        """Обрабатывает настройки тестирования."""
        form = TrainingSettingsForm(request.POST, user=request.user)

        if not form.is_valid():
            return render(
                request, 'training/testing_start.html', {'form': form}
            )

        word_type = form.cleaned_data.get('word_type')

        # Сохраняем настройки в сессию
        settings: dict = {
            'word_type': word_type,
        }
        request.session.setdefault('training_settings', settings)

        # Формируем список слов
        object_ids = self._get_word_ids(request.user, form.cleaned_data)

        if not object_ids:
            messages.warning(
                request, 'Нет слов для тренировки с выбранными параметрами!'
            )
            return redirect('testing_start')

        request.session.setdefault(
            'training_words',
            {
                'ids': object_ids,
                'type': word_type,
            },
        )
        request.session.setdefault('training_current_index', 0)
        request.session.setdefault('training_session_id', None)

        # Переходим к первому слову
        return redirect('testing_card')

    def _get_word_ids(self, user, cleaned_data) -> list:
        """Формирует список ID слов по настройкам."""

        only_en_words = cleaned_data.get('only_en_words')
        only_ru_words = cleaned_data.get('only_ru_words')
        word_type = cleaned_data.get('word_type')

        # Фильтр по типу слов
        if word_type == 'words':
            queryset = Word.words.is_active(user).order_by('-updated_at')
        elif word_type == 'phrases':
            queryset = Phrase.phrases.is_active(user).order_by('-updated_at')
        if only_en_words:
            queryset = queryset.filter(language='en')
        elif only_ru_words:
            queryset = queryset.filter(language='ru')

        # Ограничиваем количество
        object_ids: list = list(queryset.values_list('id', flat=True))

        shuffle(object_ids)
        return object_ids


class TestingCardView(LoginRequiredMixin, View):
    """Показывает текущее слово тренировки."""

    def get(self, request):
        """Показать карточку текущего слова."""
        training_words = request.session.get('training_words')
        current_index = request.session.get('training_current_index')
        training_ids = training_words['ids']

        object_type = training_words['type']
        object_id = training_ids[current_index]
        if object_type == 'words':
            current_object = Word.objects.get(pk=object_id, user=request.user)
        else:
            current_object = Phrase.objects.get(
                pk=object_id,
                user=request.user,
            )

        # Прогресс
        progress: dict = {
            'current': current_index + 1,
            'total': len(training_ids),
            'percent': (current_index + 1) / len(training_ids) * 100,
        }

        context: dict = {
            'object': current_object,
            'progress': progress,
            'word_type': request.session['training_settings']['word_type'],
        }

        return render(request, 'training/testing/testing_card.html', context)


class TestingAnswerView(LoginRequiredMixin, View):
    """Обработка ответа пользователя."""

    def post(self, request):
        """Обработка действий пользователя."""
        object_id = request.POST.get('word_id')

        training_words = request.session.get('training_words')
        object_type = training_words['type']
        training_ids = training_words['ids']
        # object_id = request.session.get("training_current_index")

        is_known: bool = request.POST.get('is_known') == 'true'
        is_abort: bool = request.POST.get('is_abort') == 'true'

        if is_abort:
            return redirect('testing_complete')

        if object_type == 'words':
            object = Word.objects.get(pk=object_id, user=request.user)
        else:
            object = Phrase.objects.get(pk=object_id, user=request.user)

        # Меняем поле is_active на False уже тут
        object.update_review_schedule(is_known)

        # Создаём сессию тренировки, если ещё нет
        if not request.session['training_session_id']:
            session = TrainingSession.objects.create(user=request.user)
            request.session['training_session_id'] = session.id
            request.session.setdefault('training_correct_count', 0)
            request.session.setdefault('training_incorrect_count', 0)
            request.session.setdefault('training_total_words', 0)

        session_id = request.session.get('training_session_id')
        session = TrainingSession.objects.get(id=session_id, user=request.user)

        # Обновляем статистику в сессии
        if is_known:
            request.session['training_correct_count'] = (
                request.session['training_correct_count'] + 1
            )
        else:
            request.session['training_incorrect_count'] = (
                request.session['training_incorrect_count'] + 1
            )

        request.session['training_total_words'] = (
            request.session['training_total_words'] + 1
        )

        # Переходим к следующему слову
        current_index = request.session.get('training_current_index', 0)
        request.session['training_current_index'] = current_index + 1

        if current_index + 1 >= len(training_ids):
            return redirect('testing_complete')

        return redirect('testing_card')


class TestingCompleteView(LoginRequiredMixin, View):
    """Завершение тренировки — вывод статистики."""

    def get(self, request):
        """Обрабатывает GET-запрос для отображения результатов тренировки.

        Выполняет следующие действия:
            1. Восполняет активные слова до минимального
               количества (ensure_min_active_items).
            2. Проверяет, что тренировка действительно
               завершена (все слова отвечены).
            3. Извлекает статистику из сессии
               (количество правильных/неправильных ответов).
            4. Сохраняет сессию тренировки в базу данных
               (модель TrainingSession).
            5. Очищает временные данные тренировки из сессии.
            6. Рассчитывает процент правильных ответов.
            7. Рендерит страницу с итоговой статистикой.

        Args:
            request (HttpRequest): Объект HTTP-запроса,
                содержащий данные сессии.

        Returns:
            HttpResponse:
                - Редирект на страницу тренировки (train_card),
                  если тренировка не завершена.
                - Рендер шаблона 'training/testing_complete.html'
                  с контекстом статистики.

        Контекст для шаблона:
            total_words (int): Общее количество отвеченных слов.
            correct_count (int): Количество правильных ответов.
            incorrect_count (int): Количество неправильных ответов.
            accuracy (float): Процент правильных ответов (округлён до 1 знака).
            word_type (str): Тип слов из настроек тренировки.
            session (TrainingSession | None): Объект сессии тренировки
                из БД (или None).

        Notes:
            - Перед рендером происходит восполнение
              активных слов до MIN_ACTIVE_WORDS.
            - Если сессия не была сохранена в БД (например, при прерывании),
              training_session будет None.
            - Данные тренировки извлекаются из сессии
              браузера и после сохранения
              полностью очищаются.
        """
        Word.ensure_min_active_items(request.user, MIN_ACTIVE_WORDS)
        Phrase.ensure_min_active_items(request.user, MIN_ACTIVE_PHRASES)

        settings = request.session.get('training_settings')

        # Получаем статистику из сессии
        total_words = request.session.get('training_total_words', 0)
        correct_count = request.session.get('training_correct_count', 0)
        incorrect_count = request.session.get('training_incorrect_count', 0)

        # Создаём сессию в БД (если ещё не создана)
        session_id = request.session.get('training_session_id')
        if session_id:
            training_session = TrainingSession.objects.get(
                id=session_id, user=request.user
            )
            training_session.ended_at = timezone.now()
            training_session.total_words = total_words
            training_session.correct_words = correct_count
            training_session.incorrect_words = incorrect_count
            training_session.save()
        else:
            return redirect('testing_start')

        clean_session(request)
        # Рассчитываем процент правильных ответов
        accuracy = 0
        if total_words > 0:
            accuracy = round(correct_count / total_words * 100, 1)

        context = {
            'total_words': total_words,
            'correct_count': correct_count,
            'incorrect_count': incorrect_count,
            'accuracy': accuracy,
            'word_type': settings['word_type'],
            'session': training_session,
        }

        return render(request, 'training/testing/testing_complete.html', context)


class ResetLearnedWordsView(LoginRequiredMixin, View):
    """Вью для сброса выученных слов.

    Переводит флаг is learned
    на False для всех слов пользователя.
    """

    def post(self, request):
        """Перевод флага is_learned на False для сброса слов."""
        Word.words.is_learned(request.user).update(
            is_learned=False,
            next_review_date=timezone.now(),
        )
        return redirect('active_words')


class DownloadWordsView(View):
    """Вью для обработки загрузки csv-файла с данными."""

    def post(self, request):
        """Обработка post-запроса."""

        form = CSVUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.cleaned_data.get('file')
            text_stream = io.TextIOWrapper(
                uploaded_file.file,
                encoding='utf-8',
                newline='',
            )
            csv_reader = csv.DictReader(text_stream)
            try:
                for row in csv_reader:
                    word = row['word']
                    if not Word.words.filter(
                        word=word,
                        user=request.user,
                    ).exists():
                        Word.objects.create(word, user=request.user)
                messages.success(
                    request,
                    'Успешно загружены слова в словарь из файла.',
                )
            except KeyError as e:
                messages.warning(
                    request,
                    'В загруженном файле не найдено ключевое слово "word".',
                )
                logger.warning(e)

            except Exception as e:
                messages.warning(
                    request,
                    'Произошла ошибка на стороне сервера.',
                )
                logger.warning(e)
                raise

        return redirect('add_word')


class CalendarView(LoginRequiredMixin, TemplateView):
    """Страница календаря тренировок."""

    template_name = 'training/training_calendar.html'


class CalendarDataView(LoginRequiredMixin, View):
    """API endpoint для получения данных о тренировках за месяц."""

    def get(self, request):
        """Возвращает JSON с тренировками за указанный месяц."""
        try:
            year = int(
                request.GET.get('year', datetime.now(tz=UTC).year),
            )
            month = int(
                request.GET.get('month', datetime.now(tz=timezone.utcы).month),
            )
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Неверный формат даты'}, status=400)

        # Получаем все тренировки пользователя за месяц
        sessions = TrainingSession.objects.filter(
            user=request.user,
            started_at__year=year,
            started_at__month=month,
        ).order_by('started_at')

        # Группируем тренировки по дням
        calendar_data = {}
        for session in sessions:
            day = session.started_at.day
            if day not in calendar_data:
                calendar_data[day] = []

            calendar_data[day].append(
                {
                    'id': session.id,
                    'time': session.started_at.strftime('%H:%M'),
                    'total_words': session.total_words,
                    'correct_words': session.correct_words,
                    'incorrect_words': session.incorrect_words,
                    'accuracy': session.accuracy,
                }
            )

        return JsonResponse(
            {
                'year': year,
                'month': month,
                'sessions': calendar_data,
            }
        )


class PracticeStartView(LoginRequiredMixin, View):
    """Вью для обработки начала практики."""

    def get(self, request):
        """
        Формирование данных в сессии для работы логики практики.

        Получение списка id объектов Word и передача их в ключ
        practice_word_ids словаря session
        """
        request.session['practice_word_ids'] = list(
            Word.objects.filter(
                user=request.user,
                is_active=True,
            ).values_list(
                'id',
                flat=True,
            )
        )
        request.session['practice_current_index'] = 0

        return render(request, 'training/practice/practice_start.html')


class PracticeCardView(LoginRequiredMixin, View):
    """Вью для обработки карточки для практики."""

    def get(self, request):
        """Обработка POST-запросе при переходе на следующую карточку."""
        practice_word_ids = request.session['practice_word_ids']
        practice_current_index = request.session['practice_current_index']

        if practice_current_index >= len(practice_word_ids):
            return redirect('practice_start')

        current_word_id = practice_word_ids[practice_current_index]
        current_word = Word.objects.get(pk=current_word_id)

        return render(
            request,
            'training/practice/practice_card.html',
            {'object': current_word},
        )


class PracticeNextView(LoginRequiredMixin, View):
    """Вью для обработки перехода на следующую карточку."""

    def post(self, request):
        """Обработка POST-запроса для перехода на следующую карточку."""

        practice_current_index = request.session['practice_current_index']

        request.session['practice_current_index'] = practice_current_index + 1

        return redirect('practice_card')
