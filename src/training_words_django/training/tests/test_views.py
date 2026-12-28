"""Тестирование маршрутов словаря, тестирования и практики."""

from django.test import SimpleTestCase
from django.urls import resolve, reverse

from training.views import (
    CalendarDataView,
    CalendarView,
    DeleteWordView,
    DetailWordView,
    EditWordView,
    SearchView,
    ShowActiveWordsView,
    ShowInactiveWordsView,
    ShowLearnedView,
    TestingAnswerView,
    TestingCardView,
    TestingCompleteView,
    TestingSetupView,
    WordCreateView,
)


class TestingUrlsTest(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        cls.args = (1,)

    def test_url_add_word_resolve_view(self):
        url = reverse('add_word')
        self.assertEqual(resolve(url).func.view_class, WordCreateView)

    def test_active_words_resolve_view(self):
        url = reverse('active_words')
        self.assertEqual(resolve(url).func.view_class, ShowActiveWordsView)

    def test_inactive_words_resolve_view(self):
        url = reverse('inactive_words')
        self.assertEqual(resolve(url).func.view_class, ShowInactiveWordsView)

    def test_learned_words_resolve_view(self):
        url = reverse('learned_words')
        self.assertEqual(resolve(url).func.view_class, ShowLearnedView)

    def test_detail_resolve_view(self):
        url = reverse('detail', args=self.args)
        self.assertEqual(resolve(url).func.view_class, DetailWordView)

    def test_edit_word_resolve_view(self):
        url = reverse('edit_word', args=self.args)
        self.assertEqual(resolve(url).func.view_class, EditWordView)

    def test_delete_word_resolve_view(self):
        url = reverse('delete_word', args=self.args)
        self.assertEqual(resolve(url).func.view_class, DeleteWordView)

    def test_testing_setup_resolve_view(self):
        url = reverse('testing_start')
        self.assertEqual(resolve(url).func.view_class, TestingSetupView)

    def test_search_words_resolve_view(self):
        url = reverse('search')
        self.assertEqual(resolve(url).func.view_class, SearchView)

    def test_testing_answer_words_resolve_view(self):
        url = reverse('testing_answer')
        self.assertEqual(resolve(url).func.view_class, TestingAnswerView)

    def test_testing_complete_words_resolve_view(self):
        url = reverse('testing_complete')
        self.assertEqual(resolve(url).func.view_class, TestingCompleteView)

    def test_testing_card_resolve_view(self):
        url = reverse('testing_card')
        self.assertEqual(resolve(url).func.view_class, TestingCardView)

    def test_testing_calendar_resolve_view(self):
        url = reverse('calendar')
        self.assertEqual(resolve(url).func.view_class, CalendarView)

    def test_testing_calendar_data_resolve_view(self):
        url = reverse('calendar_data')
        self.assertEqual(resolve(url).func.view_class, CalendarDataView)
