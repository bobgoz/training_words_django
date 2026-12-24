// Календарь тестирований
(function() {
  'use strict';

  let currentYear = new Date().getFullYear();
  let currentMonth = new Date().getMonth(); // 0-11
  let sessionsData = {};

  const monthNames = [
    'Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
    'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь'
  ];

  // Элементы DOM
  const calendarGrid = document.getElementById('calendarGrid');
  const currentMonthTitle = document.getElementById('currentMonth');
  const prevMonthBtn = document.getElementById('prevMonth');
  const nextMonthBtn = document.getElementById('nextMonth');
  const todayBtn = document.getElementById('todayBtn');
  const tooltip = document.getElementById('calendarTooltip');
  const modal = new bootstrap.Modal(document.getElementById('testingModal'));
  const modalBody = document.getElementById('modalBody');

  // Инициализация
  init();

  function init() {
    updateCalendar();

    prevMonthBtn.addEventListener('click', () => {
      currentMonth--;
      if (currentMonth < 0) {
        currentMonth = 11;
        currentYear--;
      }
      updateCalendar();
    });

    nextMonthBtn.addEventListener('click', () => {
      currentMonth++;
      if (currentMonth > 11) {
        currentMonth = 0;
        currentYear++;
      }
      updateCalendar();
    });

    todayBtn.addEventListener('click', () => {
      const today = new Date();
      currentYear = today.getFullYear();
      currentMonth = today.getMonth();
      updateCalendar();
    });

    // Скрытие тултипа при прокрутке
    document.addEventListener('scroll', hideTooltip);
  }

  async function updateCalendar() {
    // Обновляем заголовок
    currentMonthTitle.textContent = `${monthNames[currentMonth]} ${currentYear}`;

    // Загружаем данные с сервера
    try {
      const response = await fetch(`${calendarApiUrl}?year=${currentYear}&month=${currentMonth + 1}`);
      const data = await response.json();
      sessionsData = data.sessions || {};
    } catch (error) {
      console.error('Ошибка загрузки данных календаря:', error);
      sessionsData = {};
    }

    // Рендерим календарь
    renderCalendar();
  }

  function renderCalendar() {
    // Очищаем всё кроме заголовков дней недели
    const weekdayHeaders = calendarGrid.querySelectorAll('.calendar-weekday');
    calendarGrid.innerHTML = '';
    weekdayHeaders.forEach(header => calendarGrid.appendChild(header));

    // Первый день месяца
    const firstDay = new Date(currentYear, currentMonth, 1);
    // Последний день месяца
    const lastDay = new Date(currentYear, currentMonth + 1, 0);

    // День недели первого дня (0 - воскресенье, нужно преобразовать в понедельник = 0)
    let firstDayOfWeek = firstDay.getDay();
    firstDayOfWeek = firstDayOfWeek === 0 ? 6 : firstDayOfWeek - 1; // Пн = 0, Вс = 6

    // Добавляем пустые ячейки до первого дня
    for (let i = 0; i < firstDayOfWeek; i++) {
      const emptyCell = document.createElement('div');
      emptyCell.className = 'calendar-day calendar-day--empty';
      calendarGrid.appendChild(emptyCell);
    }

    // Добавляем дни месяца
    const today = new Date();
    for (let day = 1; day <= lastDay.getDate(); day++) {
      const dayCell = document.createElement('div');
      dayCell.className = 'calendar-day';

      // Проверяем, есть ли тестирования в этот день.
      const hasSessions = sessionsData[day] && sessionsData[day].length > 0;

      if (hasSessions) {
        dayCell.classList.add('calendar-day--has-sessions');
        dayCell.setAttribute('data-day', day);

        // Добавляем точки-индикаторы
        const sessionsCount = sessionsData[day].length;
        const dotsContainer = document.createElement('div');
        dotsContainer.className = 'calendar-day__dots';

        // Максимум 3 точки
        const dotsToShow = Math.min(sessionsCount, 3);
        for (let i = 0; i < dotsToShow; i++) {
          const dot = document.createElement('span');
          dot.className = 'calendar-day__dot';
          dotsContainer.appendChild(dot);
        }

        dayCell.appendChild(dotsContainer);

        // События для интерактивности
        dayCell.addEventListener('mouseenter', (e) => showTooltip(e, day));
        dayCell.addEventListener('mouseleave', hideTooltip);
        dayCell.addEventListener('click', () => showModal(day));
      }

      // Проверяем, сегодняшний ли день
      if (
        day === today.getDate() &&
        currentMonth === today.getMonth() &&
        currentYear === today.getFullYear()
      ) {
        dayCell.classList.add('calendar-day--today');
      }

      // Номер дня
      const dayNumber = document.createElement('span');
      dayNumber.className = 'calendar-day__number';
      dayNumber.textContent = day;
      dayCell.appendChild(dayNumber);

      calendarGrid.appendChild(dayCell);
    }
  }

  function showTooltip(event, day) {
    const sessions = sessionsData[day];
    if (!sessions || sessions.length === 0) return;

    const count = sessions.length;
    const pluralForm = count === 1 ? 'тестирование' : count < 5 ? 'тестирования' : 'тестирований';

    tooltip.querySelector('.calendar-tooltip__content').textContent =
      `${count} ${pluralForm}`;

    // Позиционируем тултип
    const rect = event.target.getBoundingClientRect();
    tooltip.style.left = `${rect.left + rect.width / 2}px`;
    tooltip.style.top = `${rect.top - 10}px`;
    tooltip.classList.add('calendar-tooltip--visible');
  }

  function hideTooltip() {
    tooltip.classList.remove('calendar-tooltip--visible');
  }

  function showModal(day) {
    const sessions = sessionsData[day];
    if (!sessions || sessions.length === 0) return;

    // Формируем HTML для модального окна
    let html = `<h6 class="mb-3">${day} ${monthNames[currentMonth]} ${currentYear}</h6>`;

    sessions.forEach((session, index) => {
      const accuracyClass = session.accuracy >= 80 ? 'success' : session.accuracy >= 60 ? 'warning' : 'danger';

      html += `
        <div class="testing-session-card ${index > 0 ? 'mt-3' : ''}">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <span class="fw-bold">🕐 ${session.time}</span>
            <span class="badge bg-${accuracyClass}">${session.accuracy}%</span>
          </div>
          <div class="testing-session-stats">
            <div class="stat-item">
              <span class="stat-label">Всего элементов:</span>
              <span class="stat-value">${session.total_words}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">Правильно:</span>
              <span class="stat-value text-success">${session.correct_words}</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">Неправильно:</span>
              <span class="stat-value text-danger">${session.incorrect_words}</span>
            </div>
          </div>
        </div>
      `;
    });

    modalBody.innerHTML = html;
    modal.show();
  }
})();
