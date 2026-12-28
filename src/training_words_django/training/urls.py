from django.urls import path

from . import views

urlpatterns = [
    path('new_word/', views.WordCreateView.as_view(), name='add_word'),
    path(
        'word_manager/active/',
        views.ShowActiveWordsView.as_view(),
        name='active_words',
    ),
    path(
        'word_manager/inactive/',
        views.ShowInactiveWordsView.as_view(),
        name='inactive_words',
    ),
    path(
        'word_manager/learned/',
        views.ShowLearnedView.as_view(),
        name='learned_words',
    ),
    path(
        '<slug:slug_word>/detail/',
        views.DetailWordView.as_view(),
        name='detail',
    ),
    path(
        '<slug:slug_word>/edit/',
        views.EditWordView.as_view(),
        name='edit_word',
    ),
    path(
        '<slug:slug_word>/delete/',
        views.DeleteWordView.as_view(),
        name='delete_word',
    ),
    path('search', views.SearchView.as_view(), name='search'),
    path(
        'testing/setup/',
        views.TestingSetupView.as_view(),
        name='testing_start',
    ),
    path(
        'testing/card/', views.TestingCardView.as_view(), name='testing_card'
    ),
    path(
        'testing/answer/',
        views.TestingAnswerView.as_view(),
        name='testing_answer',
    ),
    path(
        'testing/complete/',
        views.TestingCompleteView.as_view(),
        name='testing_complete',
    ),
    path(
        'download-words/',
        views.DownloadWordsView.as_view(),
        name='download_words',
    ),
    path(
        'calendar/',
        views.CalendarView.as_view(),
        name='calendar',
    ),
    path(
        'calendar/data/',
        views.CalendarDataView.as_view(),
        name='calendar_data',
    ),
    path(
        'practice/',
        views.PracticeStartView.as_view(),
        name='practice_start',
    ),
    path(
        'practice/card/',
        views.PracticeCardView.as_view(),
        name='practice_card',
    ),
    path(
        'practice/next/',
        views.PracticeNextView.as_view(),
        name='practice_next',
    ),
]
