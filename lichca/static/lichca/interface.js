(() => {
    const navigation = document.querySelector('#main-navigation');
    const toggle = document.querySelector('.nav-toggle');
    if (!navigation || !toggle) return;
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
        const expanded = toggle.getAttribute('aria-expanded') !== 'true';
        toggle.setAttribute('aria-expanded', String(expanded));
        navigation.classList.toggle('is-open', expanded);
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
            toggle.setAttribute('aria-expanded', 'false');
            navigation.classList.remove('is-open');
            toggle.focus();
        }
    });
    const path = window.location.pathname;
    const current = [...navigation.querySelectorAll('a')].filter(link => {
        const target = new URL(link.href).pathname;
        return target === path || (target !== '/' && path.startsWith(target));
    }).sort((a, b) => b.pathname.length - a.pathname.length)[0];
    const section = current || (path.includes('/ca/') && navigation.querySelector('[data-shift-navigation]'))
        || (path.startsWith('/ho-so/') && navigation.querySelector('[data-evidence-navigation]'));
    if (section) section.setAttribute('aria-current', 'page');
})();

(() => {
    const search = document.querySelector('#candidate-search');
    const cards = [...document.querySelectorAll('[data-candidate-name]')];
    if (search && cards.length) {
        const normalize = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase().trim();
        const empty = document.querySelector('.candidate-search-empty');
        const counter = document.querySelector('.candidate-search-count');
        const filter = () => {
            const query = normalize(search.value);
            let count = 0;
            for (const card of cards) {
                card.hidden = !normalize(card.dataset.candidateName).includes(query);
                if (!card.hidden) count += 1;
            }
            counter.textContent = `Hiển thị ${count} / ${cards.length} người đủ điều kiện`;
            empty.hidden = count > 0;
        };
        search.closest('.candidate-search').hidden = false;
        search.addEventListener('input', filter);
        document.querySelector('.candidate-search-reset').addEventListener('click', () => {
            search.value = '';
            filter();
            search.focus();
        });
        filter();
    }
    document.querySelector('[data-error-summary]')?.focus();
})();

(() => {
    const days = [...document.querySelectorAll('.calendar-day')];
    const choices = [...document.querySelectorAll('[data-day-target]')];
    if (!days.length || !choices.length) return;
    const narrow = window.matchMedia('(max-width: 800px)');
    const initial = days.find(day => '#' + day.id === location.hash)
        || days.find(day => day.classList.contains('is-today'))
        || days.find(day => day.querySelector('.calendar-shift'))
        || days[0];
    let selected = initial.id;
    const update = () => {
        for (const day of days) day.hidden = narrow.matches && day.id !== selected;
        for (const choice of choices) {
            if (choice.dataset.dayTarget === selected) choice.setAttribute('aria-current', 'date');
            else choice.removeAttribute('aria-current');
        }
    };
    for (const choice of choices) {
        choice.addEventListener('click', event => {
            if (!narrow.matches) return;
            event.preventDefault();
            selected = choice.dataset.dayTarget;
            update();
        });
    }
    narrow.addEventListener('change', update);
    update();
})();
